"""
Layer 2 — The Librarian  (src/ingester.py)
───────────────────────────────────────────
Context-aware "Sweet Spot" chunking with Phase 3 Visual Ingestion.

Handles:
  • Markdown files (from Web Scraper)
  • PDF Knowledge Bricks (from PDF Engine)
  • Visual Transcriptions (from Vision Worker)

Usage:
    from src.ingester import ingest_document, ingest_pdf_document, ingest_visual_data
"""

import re
import sys
import os
from pathlib import Path
from typing import Optional

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import chromadb
from langchain_text_splitters import RecursiveCharacterTextSplitter

from sitekick_config import (
    CHROMA_COLLECTION,
    DEBUG,
    VECTOR_DIR,
)
from src._embeddings import get_embedding_function

# ── Sweet-Spot Chunking Config ──────────────────────────────
SWEET_CHUNK_SIZE = 700      # target: 600-800 chars
SWEET_CHUNK_OVERLAP = 100   # ~15% overlap to preserve context

# Visual chunk threshold (Step B from Phase 3 spec)
VISUAL_CHUNK_THRESHOLD = 800

# Sentence-aware separators: never split mid-thought
SEPARATORS = [
    "\n\n",   # paragraph boundary (strongest)
    "\n",     # line boundary
    ".",      # sentence end
    "!",      # exclamation
    "?",      # question
    " ",      # word boundary (weakest)
]


def _clean_markdown(text: str) -> str:
    """Clean raw markdown before chunking."""
    text = re.sub(r"<!--.*?-->", "", text, flags=re.DOTALL)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def _get_chroma_client() -> chromadb.ClientAPI:
    """Return a persistent ChromaDB client."""
    return chromadb.PersistentClient(path=str(VECTOR_DIR))


def _get_or_create_collection(client: chromadb.ClientAPI):
    """Get or create the main Sitekick collection."""
    ef = get_embedding_function()
    return client.get_or_create_collection(
        name=CHROMA_COLLECTION,
        embedding_function=ef,
        metadata={"hnsw:space": "cosine"},
    )


def _get_splitter() -> RecursiveCharacterTextSplitter:
    """Return the Sweet-Spot text splitter."""
    return RecursiveCharacterTextSplitter(
        chunk_size=SWEET_CHUNK_SIZE,
        chunk_overlap=SWEET_CHUNK_OVERLAP,
        separators=SEPARATORS,
        length_function=len,
        is_separator_regex=False,
    )


# ─────────────────────────────────────────────────────────────
# TEXT INGESTION (Phase 2)
# ─────────────────────────────────────────────────────────────

def ingest_document(
    md_path: Path,
    source_url: str,
    *,
    force: bool = False,
    **kwargs,
) -> dict:
    """
    Ingest a Markdown file into ChromaDB using Sweet-Spot chunking.
    """
    client = _get_chroma_client()
    collection = _get_or_create_collection(client)

    if force:
        _delete_by_source(collection, source_url, data_type="text_data")

    # Check if already ingested
    try:
        existing = collection.get(
            where={"$and": [{"source": source_url}, {"type": "text_data"}]}
        )
    except Exception:
        existing = collection.get(where={"source": source_url})

    if existing and existing["ids"] and not force:
        if DEBUG:
            print(f"[Librarian] Already ingested ({len(existing['ids'])} chunks): {source_url}")
        return {
            "chunks": len(existing["ids"]),
            "source": source_url,
            "cached": True,
            "avg_chunk_size": 0,
        }

    # Read and clean
    raw_text = md_path.read_text(encoding="utf-8")
    clean_text = _clean_markdown(raw_text)

    if not clean_text:
        raise ValueError(f"No content after cleaning {md_path.name}")

    # Split
    splitter = _get_splitter()
    chunks = splitter.split_text(clean_text)

    if not chunks:
        raise ValueError(f"No chunks produced from {md_path.name}")

    avg_size = sum(len(c) for c in chunks) // len(chunks)

    if DEBUG:
        sizes = [len(c) for c in chunks]
        print(f"[Librarian] Text chunks: {len(chunks)}, "
              f"avg={avg_size}, min={min(sizes)}, max={max(sizes)}")

    # Build IDs + metadata
    ids = [f"{md_path.stem}__text_{i:04d}" for i in range(len(chunks))]
    metadatas = [
        {
            "source": source_url,
            "type": "text_data",
            "file": md_path.name,
            "chunk_index": i,
            "total_chunks": len(chunks),
            "chunk_size": len(chunks[i]),
            "word_count": kwargs.get("word_count", 0),
            "created_at": datetime.now(timezone.utc).isoformat(),
        }
        for i in range(len(chunks))
    ]

    # Upsert
    _batch_upsert(collection, ids, chunks, metadatas)

    if DEBUG:
        print(f"[Librarian] ✓ Ingested {len(chunks)} text chunks "
              f"(avg {avg_size} chars)")

    return {
        "chunks": len(chunks),
        "source": source_url,
        "cached": False,
        "avg_chunk_size": avg_size,
    }


# ─────────────────────────────────────────────────────────────
# VISUAL INGESTION (Phase 3 - Web)
# ─────────────────────────────────────────────────────────────

def ingest_visual_data(
    transcriptions: list[dict],
    page_url: str,
    *,
    force: bool = False,
) -> dict:
    """
    Ingest image transcriptions as "virtual text" chunks.
    """
    if not transcriptions:
        return {"visual_chunks": 0, "images_processed": 0, "source": page_url}

    client = _get_chroma_client()
    collection = _get_or_create_collection(client)

    if force:
        _delete_by_source(collection, page_url, data_type="visual_data")

    splitter = _get_splitter()
    all_chunks = []
    all_ids = []
    all_metas = []

    for img_idx, t in enumerate(transcriptions):
        raw = t["transcription"]
        img_src = t.get("source_url", "unknown")
        alt = t.get("alt_text", "")

        prefix = f"[Image Transcription]: "
        if alt:
            prefix += f"(Alt: {alt}) "
        content = prefix + raw

        if len(content) > VISUAL_CHUNK_THRESHOLD:
            sub_chunks = splitter.split_text(content)
        else:
            sub_chunks = [content]

        for sub_idx, chunk in enumerate(sub_chunks):
            chunk_id = f"visual_{img_idx:03d}_{sub_idx:03d}__{_hash(img_src)}"
            all_ids.append(chunk_id)
            all_chunks.append(chunk)
            all_metas.append({
                "source": page_url,
                "type": "visual_data",
                "source_url": img_src,
                "page_url": page_url,
                "alt_text": alt[:200] if alt else "",
                "image_index": img_idx,
                "sub_chunk": sub_idx,
                "chunk_size": len(chunk),
            })

    if all_chunks:
        _batch_upsert(collection, all_ids, all_chunks, all_metas)

    if DEBUG:
        print(f"[Librarian] ✓ Ingested {len(all_chunks)} visual chunks "
              f"from {len(transcriptions)} images")

    return {
        "visual_chunks": len(all_chunks),
        "images_processed": len(transcriptions),
        "source": page_url,
    }


# ─────────────────────────────────────────────────────────────
# PDF INGESTION (Phase 3 - Hybrid PDF)
# ─────────────────────────────────────────────────────────────

def ingest_pdf_document(pdf_result, *, force: bool = False) -> dict:
    """
    Ingest a processed PDFResult (Knowledge Bricks) into ChromaDB.

    Splits the combined text+visuals blocks into 'hybrid_pdf_node' chunks.

    Parameters
    ----------
    pdf_result : PDFResult
        The result object from src.pdf_processor.process_pdf().
    force : bool
        Whether to overwrite existing chunks for this file.
    """
    filename = pdf_result.filename
    client = _get_chroma_client()
    collection = _get_or_create_collection(client)

    # Clean existing data for this file
    if force:
        _delete_by_source(collection, filename)

    # Check for duplicate
    try:
        existing = collection.get(where={"source": filename})
        if existing and existing["ids"] and not force:
            if DEBUG:
                print(f"[Librarian] PDF '{filename}' already ingested ({len(existing['ids'])} chunks)")
            return {"chunks": len(existing["ids"]), "source": filename, "cached": True}
    except Exception:
        pass

    splitter = _get_splitter()
    all_chunks = []
    all_ids = []
    all_metas = []

    for brick in pdf_result.bricks:
        content = brick.combined_content
        if not content.strip():
            continue

        # Split the brick content
        chunks = splitter.split_text(content)
        
        for i, chunk in enumerate(chunks):
            chunk_id = f"{_hash(filename)}_p{brick.page_no}_{i:03d}"
            all_ids.append(chunk_id)
            all_chunks.append(chunk)
            all_metas.append({
                "source": filename,
                "type": "hybrid_pdf_node",
                "page_no": brick.page_no,
                "has_visuals": brick.has_visuals,
                "chunk_index": i,
                "chunk_size": len(chunk),
            })

    if all_chunks:
        _batch_upsert(collection, all_ids, all_chunks, all_metas)

    if DEBUG:
        print(f"[Librarian] ✓ Ingested {len(all_chunks)} hybrid PDF chunks "
              f"from {len(pdf_result.bricks)} pages")

    return {
        "chunks": len(all_chunks),
        "source": filename,
        "cached": False,
        "avg_chunk_size": sum(len(c) for c in all_chunks) // len(all_chunks) if all_chunks else 0,
    }


# ─────────────────────────────────────────────────────────────
# SHARED HELPERS
# ─────────────────────────────────────────────────────────────

def _hash(s: str) -> str:
    """Short hash for ID generation."""
    import hashlib
    return hashlib.md5(s.encode()).hexdigest()[:8]


def _batch_upsert(collection, ids, documents, metadatas, batch_size=100):
    """Upsert into ChromaDB in batches."""
    for start in range(0, len(documents), batch_size):
        end = start + batch_size
        collection.upsert(
            ids=ids[start:end],
            documents=documents[start:end],
            metadatas=metadatas[start:end],
        )


def _delete_by_source(collection, source_url: str, data_type: Optional[str] = None) -> int:
    """Delete chunks by source URL, optionally filtered by type."""
    try:
        if data_type:
            existing = collection.get(
                where={"$and": [{"source": source_url}, {"type": data_type}]}
            )
        else:
            existing = collection.get(where={"source": source_url})

        if existing and existing["ids"]:
            collection.delete(ids=existing["ids"])
            if DEBUG:
                label = f" ({data_type})" if data_type else ""
                print(f"[Librarian] Deleted {len(existing['ids'])} "
                      f"old chunks{label} for {source_url}")
            return len(existing["ids"])
    except Exception:
        pass
    return 0


def list_sources() -> dict:
    """
    List all known sources (URLs/filenames) and their chunk counts from the collection.
    Returns {"sources": [{"source_url": str, "chunk_count": int}, ...], "total": int}.
    """
    client = _get_chroma_client()
    try:
        collection = client.get_collection(
            name=CHROMA_COLLECTION,
            embedding_function=get_embedding_function(),
        )
        result = collection.get(include=["metadatas"])
        metadatas = result.get("metadatas") or []
        by_source: dict[str, dict] = {}
        for m in metadatas:
            if m and "source" in m:
                s = m["source"]
                if s not in by_source:
                    by_source[s] = {
                        "source_url": s,
                        "chunk_count": 0,
                        "word_count": m.get("word_count", 0),
                        "created_at": m.get("created_at", "Just now"),
                        "type": m.get("type", "unknown")
                    }
                by_source[s]["chunk_count"] += 1
        
        sources = sorted(by_source.values(), key=lambda x: x["source_url"])
        return {"sources": sources, "total": len(by_source)}
    except Exception as e:
        if DEBUG:
            print(f"[Librarian] list_sources error: {e}")
        return {"sources": [], "total": 0}


def get_collection_stats() -> dict:
    """Return stats about the vector store."""
    client = _get_chroma_client()
    try:
        collection = client.get_collection(
            name=CHROMA_COLLECTION,
            embedding_function=get_embedding_function(),
        )
        total = collection.count()

        try:
            visual = collection.get(where={"type": "visual_data"})
            visual_count = len(visual["ids"]) if visual and visual["ids"] else 0
        except Exception:
            visual_count = 0
            
        try:
            pdf = collection.get(where={"type": "hybrid_pdf_node"})
            pdf_count = len(pdf["ids"]) if pdf and pdf["ids"] else 0
        except Exception:
            pdf_count = 0

        return {
            "total_chunks": total,
            "text_chunks": total - visual_count - pdf_count,
            "visual_chunks": visual_count,
            "pdf_chunks": pdf_count,
            "collection": CHROMA_COLLECTION,
        }
    except Exception:
        return {
            "total_chunks": 0,
            "text_chunks": 0,
            "visual_chunks": 0,
            "pdf_chunks": 0,
            "collection": CHROMA_COLLECTION,
        }


def clear_collection() -> bool:
    """Delete the entire collection."""
    client = _get_chroma_client()
    try:
        client.delete_collection(name=CHROMA_COLLECTION)
        if DEBUG:
            print("[Librarian] ✓ Collection cleared")
        return True
    except Exception:
        return False


# ── CLI entry-point ─────────────────────────────────────────
if __name__ == "__main__":
    import sys as _sys

    if len(_sys.argv) < 3:
        print("Usage: python -m src.ingester <md_file> <source_url>")
        _sys.exit(1)

    p = Path(_sys.argv[1])
    url = _sys.argv[2]
    stats = ingest_document(p, url, force=True)
    print(f"Done → {stats}")

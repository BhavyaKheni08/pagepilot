"""
Layer 2 — The Librarian  (ingester.py)
───────────────────────────────────────
Reads scraped Markdown, splits it into chunks, embeds them,
and stores everything in a persistent ChromaDB collection.

Usage:
    from ingester import ingest_document
    stats = ingest_document(Path("data/example.md"), source_url="https://...")
"""

from pathlib import Path
from typing import Optional

import chromadb
from langchain_text_splitters import RecursiveCharacterTextSplitter

from pagepilot_config import (
    CHROMA_COLLECTION,
    CHUNK_OVERLAP,
    CHUNK_SIZE,
    DEBUG,
    VECTOR_DIR,
)
from _embeddings import get_embedding_function


def _get_chroma_client() -> chromadb.ClientAPI:
    """Return a persistent ChromaDB client."""
    return chromadb.PersistentClient(path=str(VECTOR_DIR))


def _get_or_create_collection(client: chromadb.ClientAPI):
    """Get or create the main PagePilot collection."""
    ef = get_embedding_function()
    return client.get_or_create_collection(
        name=CHROMA_COLLECTION,
        embedding_function=ef,
        metadata={"hnsw:space": "cosine"},
    )


def ingest_document(
    md_path: Path,
    source_url: str,
    *,
    force: bool = False,
) -> dict:
    """
    Ingest a Markdown file into ChromaDB.

    Parameters
    ----------
    md_path : Path
        Path to the Markdown file (output of scraper.py).
    source_url : str
        Original URL the document was scraped from.
    force : bool
        If True, delete existing chunks for this URL before re-ingesting.

    Returns
    -------
    dict
        Statistics: {"chunks": int, "source": str}
    """
    client = _get_chroma_client()
    collection = _get_or_create_collection(client)

    # Optionally clear old data for this URL
    if force:
        _delete_by_source(collection, source_url)

    # Check if already ingested
    existing = collection.get(where={"source": source_url})
    if existing and existing["ids"] and not force:
        if DEBUG:
            print(f"[Librarian] Already ingested ({len(existing['ids'])} chunks): {source_url}")
        return {"chunks": len(existing["ids"]), "source": source_url, "cached": True}

    # Read and split
    raw_text = md_path.read_text(encoding="utf-8")
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=CHUNK_SIZE,
        chunk_overlap=CHUNK_OVERLAP,
        separators=["\n## ", "\n### ", "\n\n", "\n", ". ", " ", ""],
        length_function=len,
    )
    chunks = splitter.split_text(raw_text)

    if not chunks:
        raise ValueError(f"No chunks produced from {md_path.name}")

    # Build IDs + metadata
    ids = [f"{md_path.stem}__chunk_{i:04d}" for i in range(len(chunks))]
    metadatas = [
        {
            "source": source_url,
            "file": md_path.name,
            "chunk_index": i,
            "total_chunks": len(chunks),
        }
        for i in range(len(chunks))
    ]

    # Upsert into ChromaDB (handles embedding automatically via ef)
    batch_size = 100
    for start in range(0, len(chunks), batch_size):
        end = start + batch_size
        collection.upsert(
            ids=ids[start:end],
            documents=chunks[start:end],
            metadatas=metadatas[start:end],
        )

    if DEBUG:
        print(f"[Librarian] ✓ Ingested {len(chunks)} chunks from {md_path.name}")

    return {"chunks": len(chunks), "source": source_url, "cached": False}


def _delete_by_source(collection, source_url: str) -> int:
    """Delete all chunks associated with a given source URL."""
    try:
        existing = collection.get(where={"source": source_url})
        if existing and existing["ids"]:
            collection.delete(ids=existing["ids"])
            if DEBUG:
                print(f"[Librarian] Deleted {len(existing['ids'])} old chunks for {source_url}")
            return len(existing["ids"])
    except Exception:
        pass
    return 0


def get_collection_stats() -> dict:
    """Return basic stats about the vector store."""
    client = _get_chroma_client()
    try:
        collection = client.get_collection(
            name=CHROMA_COLLECTION,
            embedding_function=get_embedding_function(),
        )
        return {
            "total_chunks": collection.count(),
            "collection": CHROMA_COLLECTION,
        }
    except Exception:
        return {"total_chunks": 0, "collection": CHROMA_COLLECTION}


def clear_collection() -> bool:
    """Delete the entire collection. Returns True on success."""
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
    import sys

    if len(sys.argv) < 3:
        print("Usage: python ingester.py <md_file> <source_url>")
        sys.exit(1)

    p = Path(sys.argv[1])
    url = sys.argv[2]
    stats = ingest_document(p, url, force=True)
    print(f"Done → {stats}")

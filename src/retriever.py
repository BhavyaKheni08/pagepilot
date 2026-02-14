"""
Layer 3 — The Scout  (src/retriever.py)
────────────────────────────────────────
Vector query engine with Phase 3 visual chunk awareness.

Distinguishes between text_data and visual_data chunks in output,
so the LLM knows when it's looking at image transcriptions.

Usage:
    from src.retriever import retrieve, retrieve_formatted
    results = retrieve("What is the pricing?", top_k=5)
"""

import sys
import os
from typing import Optional

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import chromadb

from sitekick_config import CHROMA_COLLECTION, DEBUG, VECTOR_DIR
from src._embeddings import get_embedding_function


def _get_collection():
    """Get the existing Sitekick collection."""
    client = chromadb.PersistentClient(path=str(VECTOR_DIR))
    ef = get_embedding_function()
    return client.get_collection(
        name=CHROMA_COLLECTION,
        embedding_function=ef,
    )


def retrieve(
    query: str,
    *,
    top_k: int = 5,
    source_filter: Optional[str] = None,
) -> list[dict]:
    """
    Retrieve the most relevant chunks for a query.

    Returns dicts with: text, source, score, metadata, chunk_type
    """
    try:
        collection = _get_collection()
    except Exception as e:
        if DEBUG:
            print(f"[Scout] Collection not found: {e}")
        return []

    where_filter = {"source": source_filter} if source_filter else None

    results = collection.query(
        query_texts=[query],
        n_results=top_k,
        where=where_filter,
        include=["documents", "metadatas", "distances"],
    )

    # ── Fallback logic for URL variations (e.g. www. prefix, trailing slashes) ──
    if (not results or not results["documents"] or not results["documents"][0]) and source_filter:
        def get_variations(u: str) -> list[str]:
            # Basic normalization variations
            variants = []
            
            # 1. Toggle www
            if "://www." in u:
                variants.append(u.replace("://www.", "://"))
            elif "://" in u:
                variants.append(u.replace("://", "://www."))
            
            # 2. Toggle trailing slash
            for v in list(variants) + [u]:
                if v.endswith("/"):
                    variants.append(v[:-1])
                else:
                    variants.append(v + "/")
            
            # 3. Protocol toggle (less common but worth it)
            for v in list(variants) + [u]:
                if v.startswith("https://"):
                    variants.append(v.replace("https://", "http://"))
                elif v.startswith("http://"):
                    variants.append(v.replace("http://", "https://"))
            
            return list(set(variants))

        variations = get_variations(source_filter)
        for alt in variations:
            if alt == source_filter:
                continue
            if DEBUG:
                print(f"[Scout] No exact match for {source_filter}, trying {alt}...")
            results = collection.query(
                query_texts=[query],
                n_results=top_k,
                where={"source": alt},
                include=["documents", "metadatas", "distances"],
            )
            if results and results["documents"] and results["documents"][0]:
                if DEBUG:
                    print(f"[Scout] ✓ Found chunks using variation: {alt}")
                break

    if not results or not results["documents"] or not results["documents"][0]:
        if DEBUG:
            print("[Scout] No results found.")
        return []

    output = []
    text_count = 0
    visual_count = 0

    for doc, meta, dist in zip(
        results["documents"][0],
        results["metadatas"][0],
        results["distances"][0],
    ):
        chunk_type = meta.get("type", "text_data")
        if chunk_type == "visual_data":
            visual_count += 1
        else:
            text_count += 1

        output.append(
            {
                "text": doc,
                "source": meta.get("source", "unknown"),
                "score": round(1 - dist, 4),
                "metadata": meta,
                "chunk_type": chunk_type,
            }
        )

    if DEBUG:
        scores = [o["score"] for o in output]
        print(f"[Scout] ✓ Found {len(output)} chunks "
              f"(text={text_count}, visual={visual_count}) "
              f"(best: {max(scores):.4f}, worst: {min(scores):.4f})")

    return output


def retrieve_formatted(
    query: str,
    *,
    top_k: int = 5,
    source_filter: Optional[str] = None,
) -> str:
    """
    Retrieve chunks and return a single formatted context string.

    Visual chunks get a special header so the LLM knows
    it's looking at image-derived data.
    """
    results = retrieve(query, top_k=top_k, source_filter=source_filter)
    if not results:
        return "No relevant context found in the scraped page."

    parts = []
    for i, r in enumerate(results, 1):
        chunk_type = r["chunk_type"]

        if chunk_type == "visual_data":
            img_src = r["metadata"].get("source_url", "unknown image")
            header = f"--- Visual Chunk {i} (from image: {img_src}) (relevance: {r['score']:.2f}) ---"
        else:
            header = f"--- Text Chunk {i} (relevance: {r['score']:.2f}) ---"

        parts.append(f"{header}\n{r['text']}")

    return "\n\n".join(parts)


# ── CLI entry-point ─────────────────────────────────────────
if __name__ == "__main__":
    import sys as _sys

    if len(_sys.argv) < 2:
        print("Usage: python -m src.retriever <question>")
        _sys.exit(1)

    question = " ".join(_sys.argv[1:])
    hits = retrieve(question, top_k=5)
    for h in hits:
        tag = "📷" if h["chunk_type"] == "visual_data" else "📄"
        print(f"\n{tag} [Score: {h['score']:.4f}] {h['text'][:200]}...")

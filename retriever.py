"""
Layer 3 — The Scout  (retriever.py)
────────────────────────────────────
Turns a user's question into a vector query and pulls
the top-k most relevant chunks from ChromaDB.

Usage:
    from retriever import retrieve
    results = retrieve("What is the pricing?", top_k=3)
"""

from typing import Optional

import chromadb

from pagepilot_config import CHROMA_COLLECTION, DEBUG, VECTOR_DIR
from _embeddings import get_embedding_function


def _get_collection():
    """Get the existing PagePilot collection."""
    client = chromadb.PersistentClient(path=str(VECTOR_DIR))
    ef = get_embedding_function()
    return client.get_collection(
        name=CHROMA_COLLECTION,
        embedding_function=ef,
    )


def retrieve(
    query: str,
    *,
    top_k: int = 3,
    source_filter: Optional[str] = None,
) -> list[dict]:
    """
    Retrieve the most relevant chunks for a query.

    Parameters
    ----------
    query : str
        The user's natural-language question.
    top_k : int
        Number of chunks to return (default: 3).
    source_filter : str, optional
        If provided, only return chunks from this source URL.

    Returns
    -------
    list[dict]
        Each dict contains:
            - "text":     the chunk content
            - "source":   the original URL
            - "score":    cosine similarity (lower = more similar for distance)
            - "metadata": full metadata dict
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

    if not results or not results["documents"] or not results["documents"][0]:
        if DEBUG:
            print("[Scout] No results found.")
        return []

    output = []
    for doc, meta, dist in zip(
        results["documents"][0],
        results["metadatas"][0],
        results["distances"][0],
    ):
        output.append(
            {
                "text": doc,
                "source": meta.get("source", "unknown"),
                "score": round(1 - dist, 4),  # Convert distance → similarity
                "metadata": meta,
            }
        )

    if DEBUG:
        print(f"[Scout] ✓ Found {len(output)} chunks (best score: {output[0]['score']:.4f})")

    return output


def retrieve_formatted(
    query: str,
    *,
    top_k: int = 3,
    source_filter: Optional[str] = None,
) -> str:
    """
    Retrieve chunks and return a single formatted context string,
    ready to be injected into an LLM prompt.
    """
    results = retrieve(query, top_k=top_k, source_filter=source_filter)
    if not results:
        return "No relevant context found in the scraped page."

    parts = []
    for i, r in enumerate(results, 1):
        parts.append(f"--- Chunk {i} (relevance: {r['score']:.2f}) ---\n{r['text']}")

    return "\n\n".join(parts)


# ── CLI entry-point ─────────────────────────────────────────
if __name__ == "__main__":
    import sys

    if len(sys.argv) < 2:
        print("Usage: python retriever.py <question>")
        sys.exit(1)

    question = " ".join(sys.argv[1:])
    hits = retrieve(question, top_k=5)
    for h in hits:
        print(f"\n[Score: {h['score']:.4f}] {h['text'][:200]}...")

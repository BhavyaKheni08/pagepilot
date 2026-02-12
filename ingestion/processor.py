"""
PagePilot — Document Processor
================================
Splits crawled Markdown into semantically meaningful chunks
based on heading structure, generates embeddings via the
configured LLM provider, and upserts vectors into pgvector.
"""

from __future__ import annotations

import hashlib
import logging
import re
from datetime import datetime, timezone
from typing import Any

from langchain_text_splitters import (
    MarkdownHeaderTextSplitter,
    RecursiveCharacterTextSplitter,
)

import sys, os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from config.settings import settings

logger = logging.getLogger(__name__)


# ─────────────────────────────────────────────────────────────
# 1. Markdown Chunker
# ─────────────────────────────────────────────────────────────
class MarkdownChunker:
    """
    Two-stage splitter:
      1. Split on Markdown headings (#, ##, ###) to preserve
         semantic sections.
      2. Sub-split oversized sections with a recursive character
         splitter (with overlap) so no chunk exceeds the token
         budget of the embedding model.

    Every chunk is enriched with metadata:
      - source_url   : original page URL
      - title        : page title (or first heading)
      - chunk_index  : ordinal position within the page
      - timestamp    : ISO-8601 UTC time of processing
      - headings     : accumulated heading trail (e.g. "# Intro > ## Setup")
      - content_hash : SHA-256 of the chunk text (used for dedup)
    """

    # Headers to split on (levels 1-3)
    HEADER_SPLITS = [
        ("#", "h1"),
        ("##", "h2"),
        ("###", "h3"),
    ]

    def __init__(
        self,
        chunk_size: int | None = None,
        chunk_overlap: int | None = None,
    ) -> None:
        self.chunk_size = chunk_size or settings.CHUNK_SIZE
        self.chunk_overlap = chunk_overlap or settings.CHUNK_OVERLAP

        # Stage 1: heading-aware splitter
        self._header_splitter = MarkdownHeaderTextSplitter(
            headers_to_split_on=self.HEADER_SPLITS,
            strip_headers=False,
        )

        # Stage 2: recursive size-based sub-splitter
        self._size_splitter = RecursiveCharacterTextSplitter(
            chunk_size=self.chunk_size,
            chunk_overlap=self.chunk_overlap,
            separators=["\n\n", "\n", ". ", " ", ""],
        )

    def chunk(
        self,
        markdown: str,
        source_url: str = "",
        title: str = "",
    ) -> list[dict[str, Any]]:
        """
        Split *markdown* into enriched chunks.

        Returns
        -------
        list[dict]
            Each dict has keys: ``text``, ``metadata``.
        """
        if not markdown or not markdown.strip():
            return []

        # Stage 1: split by headers
        header_docs = self._header_splitter.split_text(markdown)

        # Stage 2: sub-split any large section
        sub_docs = self._size_splitter.split_documents(header_docs)

        now = datetime.now(timezone.utc).isoformat()
        enriched: list[dict[str, Any]] = []

        for idx, doc in enumerate(sub_docs):
            text = doc.page_content.strip()
            if not text:
                continue

            # Build heading trail from header splitter metadata
            heading_trail = " > ".join(
                f"{k}: {v}"
                for k, v in (doc.metadata or {}).items()
                if k in ("h1", "h2", "h3") and v
            )

            enriched.append({
                "text": text,
                "metadata": {
                    "source_url": source_url,
                    "title": title,
                    "chunk_index": idx,
                    "timestamp": now,
                    "headings": heading_trail,
                    "content_hash": hashlib.sha256(text.encode()).hexdigest(),
                },
            })

        logger.info(
            "Chunked │ url=%s │ raw_len=%d │ chunks=%d",
            source_url, len(markdown), len(enriched),
        )
        return enriched


# ─────────────────────────────────────────────────────────────
# 2. Embedding Factory (provider-agnostic)
# ─────────────────────────────────────────────────────────────
def get_embeddings():
    """
    Return the correct LangChain Embeddings instance based on
    the configured ``LLM_PROVIDER`` in settings.

    Supported providers:
      - ``openai``   → OpenAIEmbeddings
      - ``ollama``   → OllamaEmbeddings (local)
      - ``anthropic``→ falls back to OpenAI embeddings
                       (Anthropic does not offer a first-party
                        embedding endpoint)
    """
    provider = settings.LLM_PROVIDER.lower()

    if provider == "openai" or provider == "anthropic":
        from langchain_openai import OpenAIEmbeddings

        return OpenAIEmbeddings(
            model=settings.EMBEDDING_MODEL,
            openai_api_key=settings.OPENAI_API_KEY,
            openai_api_base=settings.OPENAI_BASE_URL,
            dimensions=settings.EMBEDDING_DIMENSIONS,
        )

    if provider == "ollama":
        from langchain_community.embeddings import OllamaEmbeddings

        return OllamaEmbeddings(
            model=settings.OLLAMA_MODEL,
            base_url=settings.OLLAMA_BASE_URL,
        )

    raise ValueError(f"Unsupported LLM_PROVIDER for embeddings: {provider}")


# ─────────────────────────────────────────────────────────────
# 3. Content Processor  (orchestrates chunk → embed → store)
# ─────────────────────────────────────────────────────────────
class ContentProcessor:
    """
    End-to-end pipeline:
      Crawled pages → MarkdownChunker → Embeddings → VectorStore
    """

    def __init__(
        self,
        vector_store=None,
        chunk_size: int | None = None,
        chunk_overlap: int | None = None,
    ) -> None:
        self.chunker = MarkdownChunker(
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
        )
        self.embeddings = get_embeddings()
        self._vector_store = vector_store  # injected VectorStore instance

    @property
    def vector_store(self):
        """Lazy import to avoid circular deps at module load."""
        if self._vector_store is None:
            from backend.app.database.vector_store import VectorStore
            self._vector_store = VectorStore()
        return self._vector_store

    async def process_pages(self, pages: list[dict[str, Any]]) -> int:
        """
        Full pipeline for a batch of crawled pages.

        Parameters
        ----------
        pages : list[dict]
            Each dict must contain ``url``, ``title``, ``markdown``.

        Returns
        -------
        int
            Total number of chunks stored.
        """
        total_stored = 0

        for page in pages:
            url = page.get("url", "")
            title = page.get("title", "")
            markdown = page.get("markdown", "")

            if not markdown.strip():
                logger.debug("Skipping empty page: %s", url)
                continue

            try:
                # 1. Chunk
                chunks = self.chunker.chunk(markdown, source_url=url, title=title)
                if not chunks:
                    continue

                texts = [c["text"] for c in chunks]
                metadatas = [c["metadata"] for c in chunks]

                # 2. Embed
                vectors = await self._embed_texts(texts)

                # 3. Upsert into vector store
                stored = await self.vector_store.upsert_documents(
                    texts=texts,
                    embeddings=vectors,
                    metadatas=metadatas,
                    source_url=url,
                )
                total_stored += stored
                logger.info(
                    "Processed │ url=%s │ chunks_stored=%d", url, stored,
                )

            except Exception as exc:
                logger.error("Failed to process %s: %s", url, exc, exc_info=True)
                continue

        logger.info("Pipeline complete │ total_chunks_stored=%d", total_stored)
        return total_stored

    async def _embed_texts(self, texts: list[str]) -> list[list[float]]:
        """
        Generate embedding vectors. Uses the async API if the
        provider supports it, otherwise falls back to sync.
        """
        try:
            vectors = await self.embeddings.aembed_documents(texts)
        except NotImplementedError:
            vectors = self.embeddings.embed_documents(texts)
        return vectors

"""
PagePilot — pgvector Store
============================
Manages the embeddings table in PostgreSQL + pgvector.
Provides upsert (dedup by URL), similarity search, and
schema bootstrapping.
"""

from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Any

import psycopg2
import psycopg2.extras
from pgvector.psycopg2 import register_vector

from config.settings import settings

logger = logging.getLogger(__name__)

# ── Constants ────────────────────────────────────────────────
DEFAULT_TABLE = "site_embeddings"


class VectorStore:
    """
    Thin wrapper around psycopg2 + pgvector.

    Responsibilities
    ----------------
    1. Bootstrap: create the table & index if missing.
    2. Upsert:    insert new chunks, skip or update existing
                  ones for the same URL (content-hash dedup).
    3. Search:    cosine-similarity nearest-neighbour lookup.
    """

    def __init__(
        self,
        table_name: str = DEFAULT_TABLE,
        dimensions: int | None = None,
    ) -> None:
        self.table_name = table_name
        self.dimensions = dimensions or settings.EMBEDDING_DIMENSIONS
        self._conn: psycopg2.extensions.connection | None = None

    # ── Connection management ───────────────────────────────
    def _get_conn(self) -> psycopg2.extensions.connection:
        """
        Return an open psycopg2 connection, reconnecting if needed.
        Registers the pgvector type adaptor on every new connection.
        """
        if self._conn is None or self._conn.closed:
            try:
                self._conn = psycopg2.connect(
                    host=settings.POSTGRES_HOST,
                    port=settings.POSTGRES_PORT,
                    dbname=settings.POSTGRES_DB,
                    user=settings.POSTGRES_USER,
                    password=settings.POSTGRES_PASSWORD,
                    cursor_factory=psycopg2.extras.RealDictCursor,
                    connect_timeout=10,
                )
                self._conn.autocommit = False
                register_vector(self._conn)
                logger.info("Connected to PostgreSQL at %s:%s", settings.POSTGRES_HOST, settings.POSTGRES_PORT)
            except psycopg2.OperationalError as exc:
                logger.error("Database connection failed: %s", exc)
                raise
        return self._conn

    def close(self) -> None:
        """Close the underlying connection."""
        if self._conn and not self._conn.closed:
            self._conn.close()
            logger.info("Database connection closed.")

    # ── Schema Bootstrap ────────────────────────────────────
    async def ensure_table(self) -> None:
        """
        Create the vector extension, embeddings table, and
        indexes if they do not already exist.
        """
        conn = self._get_conn()
        try:
            with conn.cursor() as cur:
                # Extension
                cur.execute("CREATE EXTENSION IF NOT EXISTS vector;")

                # Table
                cur.execute(f"""
                    CREATE TABLE IF NOT EXISTS {self.table_name} (
                        id            SERIAL PRIMARY KEY,
                        content       TEXT NOT NULL,
                        source_url    TEXT NOT NULL,
                        embedding     vector({self.dimensions}),
                        title         TEXT DEFAULT '',
                        headings      TEXT DEFAULT '',
                        chunk_index   INTEGER DEFAULT 0,
                        content_hash  TEXT NOT NULL,
                        metadata      JSONB DEFAULT '{{}}'::jsonb,
                        created_at    TIMESTAMPTZ DEFAULT NOW(),
                        updated_at    TIMESTAMPTZ DEFAULT NOW()
                    );
                """)

                # Unique constraint on (source_url, content_hash) for dedup
                cur.execute(f"""
                    CREATE UNIQUE INDEX IF NOT EXISTS uq_{self.table_name}_url_hash
                    ON {self.table_name} (source_url, content_hash);
                """)

                # HNSW index for fast ANN search (better for concurrent writes than IVFFlat)
                cur.execute(f"""
                    CREATE INDEX IF NOT EXISTS idx_{self.table_name}_hnsw
                    ON {self.table_name}
                    USING hnsw (embedding vector_cosine_ops)
                    WITH (m = 16, ef_construction = 64);
                """)

            conn.commit()
            logger.info("Table '%s' is ready (dims=%d).", self.table_name, self.dimensions)

        except Exception as exc:
            conn.rollback()
            logger.error("Schema bootstrap failed: %s", exc)
            raise

    # ── Upsert ──────────────────────────────────────────────
    async def upsert_documents(
        self,
        texts: list[str],
        embeddings: list[list[float]],
        metadatas: list[dict[str, Any]],
        source_url: str,
    ) -> int:
        """
        Insert chunks into the vector table. If a row with the
        same ``(source_url, content_hash)`` already exists it is
        updated in place (ON CONFLICT … DO UPDATE).

        Parameters
        ----------
        texts       : chunk text content
        embeddings  : corresponding embedding vectors
        metadatas   : per-chunk metadata dicts
        source_url  : the URL these chunks originate from

        Returns
        -------
        int : number of rows upserted
        """
        await self.ensure_table()
        conn = self._get_conn()

        upserted = 0

        try:
            with conn.cursor() as cur:
                for text, emb, meta in zip(texts, embeddings, metadatas):
                    content_hash = meta.get("content_hash", "")
                    title = meta.get("title", "")
                    headings = meta.get("headings", "")
                    chunk_index = meta.get("chunk_index", 0)

                    # Strip heavy keys before storing as JSONB
                    store_meta = {
                        k: v for k, v in meta.items()
                        if k not in ("content_hash", "title", "headings", "chunk_index")
                    }

                    cur.execute(
                        f"""
                        INSERT INTO {self.table_name}
                            (content, source_url, embedding, title, headings,
                             chunk_index, content_hash, metadata, updated_at)
                        VALUES
                            (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                        ON CONFLICT (source_url, content_hash)
                        DO UPDATE SET
                            content      = EXCLUDED.content,
                            embedding    = EXCLUDED.embedding,
                            title        = EXCLUDED.title,
                            headings     = EXCLUDED.headings,
                            chunk_index  = EXCLUDED.chunk_index,
                            metadata     = EXCLUDED.metadata,
                            updated_at   = EXCLUDED.updated_at
                        """,
                        (
                            text,
                            source_url,
                            emb,
                            title,
                            headings,
                            chunk_index,
                            content_hash,
                            psycopg2.extras.Json(store_meta),
                            datetime.now(timezone.utc),
                        ),
                    )
                    upserted += 1

            conn.commit()
            logger.info(
                "Upserted %d chunks for %s into '%s'.",
                upserted, source_url, self.table_name,
            )

        except psycopg2.Error as exc:
            conn.rollback()
            logger.error("Upsert failed for %s: %s", source_url, exc)
            raise

        return upserted

    # ── Delete by URL ───────────────────────────────────────
    async def delete_by_url(self, source_url: str) -> int:
        """
        Remove all chunks for a given URL. Useful before
        a full re-crawl of a single page.
        """
        conn = self._get_conn()
        try:
            with conn.cursor() as cur:
                cur.execute(
                    f"DELETE FROM {self.table_name} WHERE source_url = %s",
                    (source_url,),
                )
                deleted = cur.rowcount
            conn.commit()
            logger.info("Deleted %d rows for %s.", deleted, source_url)
            return deleted
        except psycopg2.Error as exc:
            conn.rollback()
            logger.error("Delete failed for %s: %s", source_url, exc)
            raise

    # ── Similarity Search ───────────────────────────────────
    async def similarity_search(
        self,
        query_embedding: list[float],
        top_k: int = 5,
        source_url_filter: str | None = None,
    ) -> list[dict[str, Any]]:
        """
        Find the *top_k* most similar chunks by cosine distance.

        Returns
        -------
        list[dict]
            Each dict: id, content, source_url, title, headings,
            score (1 - cosine_distance), metadata.
        """
        conn = self._get_conn()
        try:
            with conn.cursor() as cur:
                where_clause = ""
                params: list[Any] = [query_embedding, top_k]

                if source_url_filter:
                    where_clause = "WHERE source_url = %s"
                    params = [query_embedding, source_url_filter, top_k]

                query = f"""
                    SELECT
                        id,
                        content,
                        source_url,
                        title,
                        headings,
                        chunk_index,
                        metadata,
                        1 - (embedding <=> %s) AS score
                    FROM {self.table_name}
                    {where_clause}
                    ORDER BY embedding <=> %s
                    LIMIT %s
                """

                if source_url_filter:
                    cur.execute(query, (query_embedding, source_url_filter, query_embedding, top_k))
                else:
                    cur.execute(query, (query_embedding, query_embedding, top_k))

                rows = cur.fetchall()

            return [dict(row) for row in rows]

        except psycopg2.Error as exc:
            logger.error("Similarity search failed: %s", exc)
            raise

    # ── Stats ───────────────────────────────────────────────
    async def count(self, source_url: str | None = None) -> int:
        """Return the total number of stored chunks."""
        conn = self._get_conn()
        with conn.cursor() as cur:
            if source_url:
                cur.execute(
                    f"SELECT COUNT(*) AS cnt FROM {self.table_name} WHERE source_url = %s",
                    (source_url,),
                )
            else:
                cur.execute(f"SELECT COUNT(*) AS cnt FROM {self.table_name}")
            return cur.fetchone()["cnt"]

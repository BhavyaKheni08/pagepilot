"""
Sitekick — pgvector Store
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
import psycopg2.pool
from pgvector.psycopg2 import register_vector

from app.config.settings import settings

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

    _pool: psycopg2.pool.ThreadedConnectionPool | None = None

    def __init__(
        self,
        table_name: str = DEFAULT_TABLE,
        dimensions: int | None = None,
    ) -> None:
        self.table_name = table_name
        self.dimensions = dimensions or settings.EMBEDDING_DIMENSIONS

    @classmethod
    def initialize_pool(cls):
        """Initialize the connection pool."""
        if cls._pool is None:
            try:
                cls._pool = psycopg2.pool.ThreadedConnectionPool(
                    minconn=1,
                    maxconn=20,
                    host=settings.POSTGRES_HOST,
                    port=settings.POSTGRES_PORT,
                    dbname=settings.POSTGRES_DB,
                    user=settings.POSTGRES_USER,
                    password=settings.POSTGRES_PASSWORD,
                    connect_timeout=10,
                )
                logger.info("Database connection pool initialized.")
            except Exception as e:
                logger.error(f"Failed to initialize database pool: {e}")
                raise

    @classmethod
    def close_pool(cls):
        """Close the connection pool."""
        if cls._pool:
            cls._pool.closeall()
            cls._pool = None
            logger.info("Database connection pool closed.")

    def _get_conn(self) -> psycopg2.extensions.connection:
        """
        Acquire a connection from the pool.
        """
        if self._pool is None:
            self.initialize_pool()
        
        try:
            conn = self._pool.getconn()
            # Register vector adaptor on the connection
            register_vector(conn)
            return conn
        except Exception as e:
            logger.error(f"Failed to get connection from pool: {e}")
            raise

    def _release_conn(self, conn):
        """Release a connection back to the pool."""
        if self._pool and conn:
            self._pool.putconn(conn)

    def close(self) -> None:
        """Deprecated: Connection management is now pooled."""
        pass

    # ── Schema Bootstrap ────────────────────────────────────
    async def ensure_table(self) -> None:
        """
        Create the vector extension, embeddings table, and
        indexes if they do not already exist.
        """
        conn = self._get_conn()
        try:
            with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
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
                        updated_at    TIMESTAMPTZ DEFAULT NOW(),
                        parent_header TEXT DEFAULT '',
                        modality      TEXT DEFAULT 'text',
                        search_vector tsvector GENERATED ALWAYS AS (
                            to_tsvector('english', content || ' ' || title || ' ' || headings)
                        ) STORED
                    );
                """)

                # Unique constraint on (source_url, content_hash) for dedup
                cur.execute(f"""
                    CREATE UNIQUE INDEX IF NOT EXISTS uq_{self.table_name}_url_hash
                    ON {self.table_name} (source_url, content_hash);
                """)

                # HNSW index for fast ANN search
                cur.execute(f"""
                    CREATE INDEX IF NOT EXISTS idx_{self.table_name}_hnsw
                    ON {self.table_name}
                    USING hnsw (embedding vector_cosine_ops)
                    WITH (m = 16, ef_construction = 64);
                """)
                
                # GIN index for fast Full-Text Search
                cur.execute(f"""
                    CREATE INDEX IF NOT EXISTS idx_{self.table_name}_search
                    ON {self.table_name} USING GIN (search_vector);
                """)

            conn.commit()
            logger.info("Table '%s' is ready with Hybrid Search support.", self.table_name)

        except Exception as exc:
            conn.rollback()
            logger.error("Schema bootstrap failed: %s", exc)
            raise
        finally:
            self._release_conn(conn)

    # ── Upsert ──────────────────────────────────────────────
    async def upsert_documents(
        self,
        texts: list[str],
        embeddings: list[list[float]],
        metadatas: list[dict[str, Any]],
        source_url: str,
    ) -> None:
        """
        Insert or update documents in the vector store.
        Uses (source_url, content_hash) for conflict detection.
        """
        if not texts:
            return

        import hashlib

        conn = self._get_conn()
        try:
            with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
                for i in range(len(texts)):
                    content = texts[i]
                    embedding = embeddings[i]
                    meta = metadatas[i]
                    
                    # Generate content hash for dedup
                    content_hash = hashlib.md5(content.encode("utf-8")).hexdigest()
                    
                    # Extract fields from metadata if available
                    title = meta.get("title", "")
                    headings = meta.get("headings", "")
                    chunk_index = meta.get("chunk_index", 0)
                    parent_header = meta.get("parent_header", "")
                    modality = meta.get("modality", "text")
                    
                    query = f"""
                        INSERT INTO {self.table_name} (
                            content, source_url, embedding, title, headings, 
                            chunk_index, content_hash, metadata, parent_header, modality,
                            updated_at
                        )
                        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, NOW())
                        ON CONFLICT (source_url, content_hash) DO UPDATE SET
                            embedding = EXCLUDED.embedding,
                            metadata = EXCLUDED.metadata,
                            updated_at = NOW()
                    """
                    cur.execute(query, (
                        content, source_url, embedding, title, headings,
                        chunk_index, content_hash, psycopg2.extras.Json(meta),
                        parent_header, modality
                    ))
            conn.commit()
            logger.info("Upserted %d documents for %s", len(texts), source_url)
        except Exception as e:
            conn.rollback()
            logger.error("Failed to upsert documents: %s", e)
            raise
        finally:
            self._release_conn(conn)

    # ── Similarity Search ───────────────────────────────────
    async def hybrid_search(
        self,
        query_text: str,
        query_embedding: list[float],
        top_k: int = 5,
        source_url_filter: str | None = None,
    ) -> list[dict[str, Any]]:
        """
        Perform a Hybrid Search combining Vector Similarity and Keyword BM25.
        Uses Reciprocal Rank Fusion (RRF) to merge the results.
        """
        conn = self._get_conn()
        try:
            with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
                # 1. Vector Search Query
                vector_q = f"""
                    SELECT id, 1 AS rank_type
                    FROM {self.table_name}
                    {"WHERE source_url = %s" if source_url_filter else ""}
                    ORDER BY embedding <=> %s::vector
                    LIMIT {top_k * 2}
                """
                
                # 2. Keyword Search Query (using ts_rank for BM25-like scoring)
                keyword_q = f"""
                    SELECT id, 2 AS rank_type
                    FROM {self.table_name}
                    WHERE search_vector @@ plainto_tsquery('english', %s)
                    {"AND source_url = %s" if source_url_filter else ""}
                    ORDER BY ts_rank(search_vector, plainto_tsquery('english', %s)) DESC
                    LIMIT {top_k * 2}
                """
                
                # Execute Vector Search
                v_params = (source_url_filter, query_embedding) if source_url_filter else (query_embedding,)
                cur.execute(vector_q, v_params)
                vector_results = cur.fetchall()
                
                # Execute Keyword Search
                k_params = (query_text, source_url_filter, query_text) if source_url_filter else (query_text, query_text)
                cur.execute(keyword_q, k_params)
                keyword_results = cur.fetchall()
                
                # 3. Reciprocal Rank Fusion (RRF)
                # Purely based on position in results
                rrf_scores = {} # id -> score
                k = 60 # constant
                
                for i, row in enumerate(vector_results):
                    doc_id = row["id"]
                    rrf_scores[doc_id] = rrf_scores.get(doc_id, 0) + (1.0 / (k + i + 1))
                    
                for i, row in enumerate(keyword_results):
                    doc_id = row["id"]
                    rrf_scores[doc_id] = rrf_scores.get(doc_id, 0) + (1.0 / (k + i + 1))
                
                # Sort by score and take top_k
                top_ids = sorted(rrf_scores.items(), key=lambda x: x[1], reverse=True)[:top_k]
                
                if not top_ids:
                    return []
                    
                # 4. Fetch the actual content for the top IDs
                target_ids = [tid for tid, _ in top_ids]
                cur.execute(
                    f"SELECT id, content, source_url, title, headings, chunk_index, metadata FROM {self.table_name} WHERE id = ANY(%s)",
                    (target_ids,)
                )
                final_rows = cur.fetchall()
                
                # Re-sort to maintain RRF order
                id_to_row = {row["id"]: dict(row) for row in final_rows}
                return [id_to_row[tid] for tid, _ in top_ids if tid in id_to_row]

        except Exception as exc:
            logger.error("Hybrid search failed: %s", exc)
            raise
        finally:
            self._release_conn(conn)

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
            with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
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
                        1 - (embedding <=> %s::vector) AS score
                    FROM {self.table_name}
                    {where_clause}
                    ORDER BY embedding <=> %s::vector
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
        finally:
            self._release_conn(conn)

    # ── Stats ───────────────────────────────────────────────
    async def count(self, source_url: str | None = None) -> int:
        """Return the total number of stored chunks."""
        conn = self._get_conn()
        try:
            with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
                if source_url:
                    cur.execute(
                        f"SELECT COUNT(*) AS cnt FROM {self.table_name} WHERE source_url = %s",
                        (source_url,),
                    )
                else:
                    cur.execute(f"SELECT COUNT(*) AS cnt FROM {self.table_name}")
                return cur.fetchone()["cnt"]
        finally:
            self._release_conn(conn)

    async def list_sources(self) -> dict[str, Any]:
        """
        List all unique source URLs and their chunk counts.
        """
        conn = self._get_conn()
        try:
            with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
                cur.execute(f"""
                    SELECT 
                        source_url, 
                        COUNT(*) AS chunk_count,
                        MAX(created_at) AS last_updated,
                        SUM((metadata->>'word_count')::int) as word_count
                    FROM {self.table_name}
                    GROUP BY source_url
                    ORDER BY last_updated DESC
                """)
                rows = cur.fetchall()
                sources = []
                for row in rows:
                    sources.append({
                        "source_url": row["source_url"],
                        "chunk_count": row["chunk_count"],
                        "word_count": row["word_count"] or 0,
                        "created_at": row["last_updated"].isoformat() if row["last_updated"] else None
                    })
                return {
                    "sources": sources,
                    "total": len(sources)
                }
        finally:
            self._release_conn(conn)

    async def clear_all(self) -> bool:
        """
        Delete all records from the table.
        """
        conn = self._get_conn()
        try:
            with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
                cur.execute(f"TRUNCATE TABLE {self.table_name}")
            conn.commit()
            logger.info("Vector store collection cleared.")
            return True
        except Exception as e:
            conn.rollback()
            logger.error(f"Failed to clear collection: {e}")
            return False
        finally:
            self._release_conn(conn)

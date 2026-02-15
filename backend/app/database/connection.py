"""
Database Connection & pgvector Setup
=====================================
Manages the async connection pool to PostgreSQL 16 + pgvector.
Ensures the `vector` extension is enabled on first connect.
"""

from __future__ import annotations

import psycopg2
from psycopg2.extras import RealDictCursor

from app.config.settings import settings


def get_connection():
    """
    Returns a psycopg2 connection using credentials from settings.
    Enables the pgvector extension if not already present.
    """
    conn = psycopg2.connect(
        host=settings.POSTGRES_HOST,
        port=settings.POSTGRES_PORT,
        dbname=settings.POSTGRES_DB,
        user=settings.POSTGRES_USER,
        password=settings.POSTGRES_PASSWORD,
        cursor_factory=RealDictCursor,
    )
    # Ensure pgvector extension is active
    with conn.cursor() as cur:
        cur.execute("CREATE EXTENSION IF NOT EXISTS vector;")
    conn.commit()
    return conn


def create_embeddings_table(conn, table_name: str = "site_embeddings", dimensions: int = 1536):
    """
    Creates the embeddings table if it doesn't exist.

    Columns
    -------
    id          : SERIAL PRIMARY KEY
    content     : TEXT              — the original text chunk
    url         : TEXT              — source page URL
    embedding   : vector(dim)      — the embedding vector
    metadata    : JSONB             — extra metadata (title, crawl date, etc.)
    created_at  : TIMESTAMPTZ      — auto-set on insert
    """
    with conn.cursor() as cur:
        cur.execute(f"""
            CREATE TABLE IF NOT EXISTS {table_name} (
                id          SERIAL PRIMARY KEY,
                content     TEXT NOT NULL,
                url         TEXT,
                embedding   vector({dimensions}),
                metadata    JSONB DEFAULT '{{}}'::jsonb,
                created_at  TIMESTAMPTZ DEFAULT NOW()
            );
        """)
        # Create an index for fast similarity search
        cur.execute(f"""
            CREATE INDEX IF NOT EXISTS idx_{table_name}_embedding
            ON {table_name}
            USING ivfflat (embedding vector_cosine_ops)
            WITH (lists = 100);
        """)
    conn.commit()

"""
PagePilot — Centralized Configuration
=======================================
Uses Pydantic BaseSettings for environment variable management.
All secrets and tunables are declared here with sensible defaults.

Load order:
  1. Environment variables
  2. .env file (auto-loaded by BaseSettings)
"""

from __future__ import annotations

from typing import Literal, Optional

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """
    Application-wide settings, automatically populated from
    environment variables and the `.env` file at the project root.
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",              # silently ignore unknown env vars
        case_sensitive=False,
    )

    # ── Project Metadata ────────────────────────────────────
    APP_NAME: str = "PagePilot"
    APP_VERSION: str = "0.1.0"
    DEBUG: bool = False

    # ── Database (PostgreSQL + pgvector) ────────────────────
    POSTGRES_USER: str = "pagepilot"
    POSTGRES_PASSWORD: str = "pagepilot_secret"
    POSTGRES_DB: str = "pagepilot_db"
    POSTGRES_HOST: str = "localhost"
    POSTGRES_PORT: int = 5432

    @property
    def DATABASE_URL(self) -> str:
        """Fully-qualified PostgreSQL connection string."""
        return (
            f"postgresql://{self.POSTGRES_USER}:{self.POSTGRES_PASSWORD}"
            f"@{self.POSTGRES_HOST}:{self.POSTGRES_PORT}/{self.POSTGRES_DB}"
        )

    # ── LLM Provider Toggle ────────────────────────────────
    LLM_PROVIDER: Literal["openai", "ollama", "anthropic"] = "openai"

    # ── OpenAI ──────────────────────────────────────────────
    OPENAI_API_KEY: Optional[str] = None
    OPENAI_BASE_URL: str = "https://api.openai.com/v1"
    OPENAI_MODEL: str = "gpt-4o"

    # ── Anthropic ───────────────────────────────────────────
    ANTHROPIC_API_KEY: Optional[str] = None
    ANTHROPIC_BASE_URL: str = "https://api.anthropic.com"
    ANTHROPIC_MODEL: str = "claude-sonnet-4-20250514"

    # ── Ollama (Local) ──────────────────────────────────────
    OLLAMA_BASE_URL: str = "http://localhost:11434"
    OLLAMA_MODEL: str = "llama3"

    # ── Embeddings ──────────────────────────────────────────
    EMBEDDING_MODEL: str = "text-embedding-3-small"
    EMBEDDING_DIMENSIONS: int = 1536

    # ── Ingestion ───────────────────────────────────────────
    CRAWL_MAX_PAGES: int = 100
    CHUNK_SIZE: int = 512
    CHUNK_OVERLAP: int = 64


# ── Singleton ────────────────────────────────────────────────
settings = Settings()

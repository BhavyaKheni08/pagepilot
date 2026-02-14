"""
PagePilot — Global Configuration
─────────────────────────────────
Centralises every tuneable knob into one place.
Reads from .env first; falls back to sensible defaults.
"""

import os
from pathlib import Path
from dotenv import load_dotenv

# ── Load .env once at import time ───────────────────────────
load_dotenv()

# ── Paths ───────────────────────────────────────────────────
BASE_DIR   = Path(__file__).resolve().parent
DATA_DIR   = BASE_DIR / "data"
VECTOR_DIR = BASE_DIR / "vector_db"
TEMP_DIR   = BASE_DIR / "temp_assets"  # PDF extracted images

# Create runtime directories automatically
DATA_DIR.mkdir(exist_ok=True)
VECTOR_DIR.mkdir(exist_ok=True)
TEMP_DIR.mkdir(exist_ok=True)

# ── Application ─────────────────────────────────────────────
APP_NAME = os.getenv("APP_NAME", "PagePilot")
DEBUG    = os.getenv("DEBUG", "false").lower() == "true"

# ── LLM Provider Selection ─────────────────────────────────
# Priority: GEMINI_API_KEY → OPENAI_API_KEY → Ollama (no key needed)
GEMINI_API_KEY   = os.getenv("GEMINI_API_KEY", "")
OPENAI_API_KEY   = os.getenv("OPENAI_API_KEY", "")
OLLAMA_BASE_URL  = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
OLLAMA_MODEL     = os.getenv("OLLAMA_MODEL", "llama3")

# ── Vision (Llama 3.2-Vision via Ollama) ───────────────────
VISION_MODEL   = os.getenv("VISION_MODEL", "llama3.2-vision")
VISION_ENABLED = os.getenv("VISION_ENABLED", "true").lower() == "true"


def get_llm_provider() -> str:
    """Return the active LLM provider name based on available API keys."""
    if GEMINI_API_KEY and not GEMINI_API_KEY.startswith("your-"):
        return "gemini"
    if OPENAI_API_KEY and not OPENAI_API_KEY.startswith("sk-your"):
        return "openai"
    return "ollama"


# ── Gemini ──────────────────────────────────────────────────
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.0-flash")

# ── OpenAI ──────────────────────────────────────────────────
OPENAI_MODEL    = os.getenv("OPENAI_MODEL", "gpt-4o")
OPENAI_BASE_URL = os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1")

# ── Embeddings ──────────────────────────────────────────────
EMBEDDING_MODEL      = os.getenv("EMBEDDING_MODEL", "nomic-embed-text")
EMBEDDING_DIMENSIONS = int(os.getenv("EMBEDDING_DIMENSIONS", "768"))

# ── Ingestion Tuning ───────────────────────────────────────
CHUNK_SIZE    = int(os.getenv("CHUNK_SIZE", "512"))
CHUNK_OVERLAP = int(os.getenv("CHUNK_OVERLAP", "64"))
CRAWL_MAX_PAGES = int(os.getenv("CRAWL_MAX_PAGES", "100"))
PDF_DPI = int(os.getenv("PDF_DPI", "300"))

# ── ChromaDB ────────────────────────────────────────────────
CHROMA_COLLECTION = "pagepilot_docs"

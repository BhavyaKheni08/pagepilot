"""
Sitekick RAG API
─────────────────
FastAPI app that exposes scrape, ingest, and chat for the Sitekick frontend.
Uses sitekick_config and src/ (scraper, ingester, rag_chain).
Run from project root: uvicorn api.main:app --reload --port 8000
"""

import sys
from pathlib import Path

# Ensure project root is on path when running as uvicorn api.main:app
_root = Path(__file__).resolve().parent.parent
if str(_root) not in sys.path:
    sys.path.insert(0, str(_root))

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from api.routers import sources, chat

app = FastAPI(
    title="Sitekick RAG API",
    description="Scrape, ingest, and chat over web/PDF content for Sitekick.",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(sources.router, prefix="/sources", tags=["sources"])
app.include_router(chat.router, prefix="/chat", tags=["chat"])


@app.get("/health", tags=["system"])
async def health_check():
    """Liveness probe."""
    try:
        from src.rag_chain import get_provider_info
        info = get_provider_info()
        return {"status": "ok", "provider": info.get("display", "unknown")}
    except Exception as e:
        return {"status": "ok", "provider": "unconfigured", "error": str(e)}


@app.get("/provider", tags=["system"])
async def provider():
    """Return current LLM provider info for UI."""
    try:
        from src.rag_chain import get_provider_info
        return get_provider_info()
    except Exception as e:
        return {"display": "Not configured", "error": str(e)}


@app.delete("/collection", tags=["system"])
async def clear_collection():
    """Reset vector DB (clear all ingested content)."""
    from src.ingester import clear_collection as do_clear
    ok = do_clear()
    return {"ok": ok, "message": "Collection cleared" if ok else "Clear failed"}

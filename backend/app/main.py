"""
PagePilot — FastAPI Entry Point
================================
Initializes the FastAPI application, registers routers,
and configures middleware for the autonomous multi-agent
site representative.
"""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from config.settings import settings


# ── Lifespan ────────────────────────────────────────────────
@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Startup / shutdown hook.
    - On startup: verify DB connection, warm LLM provider.
    - On shutdown: close pools gracefully.
    """
    # TODO: initialize DB pool & verify pgvector extension
    # TODO: warm-up LLM provider connection
    print(f"🚀 PagePilot starting — LLM provider: {settings.LLM_PROVIDER}")
    yield
    print("🛑 PagePilot shutting down…")


# ── App Factory ─────────────────────────────────────────────
app = FastAPI(
    title="PagePilot",
    description="Autonomous multi-agent site representative powered by LangGraph.",
    version="0.1.0",
    lifespan=lifespan,
)

# CORS — allow all origins during development
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ── Health Check ────────────────────────────────────────────
@app.get("/health", tags=["system"])
async def health_check():
    """Simple liveness probe."""
    return {
        "status": "ok",
        "llm_provider": settings.LLM_PROVIDER,
    }


# ── Root ────────────────────────────────────────────────────
@app.get("/", tags=["system"])
async def root():
    return {"message": "Welcome to PagePilot 🧭"}

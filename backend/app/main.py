from contextlib import asynccontextmanager
from typing import AsyncGenerator

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from app.config.settings import settings
from app.database.vector_store import VectorStore
from app.graph.builder import sitekick_graph
from app.services.vault_service import vault_service


# ── Lifespan ────────────────────────────────────────────────
@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """
    Startup / shutdown hook.
    """
    # Initialize DB pool
    VectorStore.initialize_pool()
    
    # Bootstrap schema
    store = VectorStore()
    await store.ensure_table()
    
    print(f"🚀 Sitekick starting — LLM provider: {settings.LLM_PROVIDER}")
    yield
    
    # Shutdown DB pool
    VectorStore.close_pool()
    print("🛑 Sitekick shutting down…")


# ── App Factory ─────────────────────────────────────────────
app = FastAPI(
    title="Sitekick",
    description="Autonomous multi-agent site representative powered by LangGraph.",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

from fastapi.staticfiles import StaticFiles
from app.api.widget import router as widget_router
import os

app.include_router(widget_router)
static_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "static")
app.mount("/static", StaticFiles(directory=static_dir), name="static")


from pydantic import BaseModel

class ChatRequest(BaseModel):
    user_message: str
    session_id: str = "default"

# ── Chat Endpoint ───────────────────────────────────────────
@app.post("/chat", tags=["chat"])
async def chat(request: ChatRequest):
    """
    Invoke the Sitekick multi-agent graph.
    """
    try:
        user_message = request.user_message
        session_id = request.session_id
        
        # Initial State
        initial_state = {
            "user_message": user_message,
            "conversation_history": [], # TODO: Load from session storage
            "session_metrics": {
                "user_intent_score": 0,
                "turns": 0,
                "feature_questions": 0,
                "pricing_questions": 0,
                "competitor_comparisons": 0,
                "signup_signals": 0,
                "cta_triggered": False
            },
            "lead_info": {
                "email": None,
                "name": None,
                "is_business_email": False,
                "is_priority": False
            },
            "status": "started"
        }
        
        # Run graph
        config = {"configurable": {"thread_id": session_id}}
        result = await sitekick_graph.ainvoke(initial_state, config=config)
        
        assistant_response = result.get("closer_response") or result.get("draft_response")
        metrics = result.get("session_metrics")
        
        # Save to vault
        vault_service.save_message(
            session_id=session_id,
            user_message=user_message,
            assistant_message=assistant_response,
            metrics=metrics
        )
        
        return {
            "response": assistant_response,
            "metrics": metrics,
            "lead_captured": result.get("lead_info", {}).get("email") is not None
        }

    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))


from app.ingestion.manager import SitekickCrawlManager

# ── Sources Endpoint ──────────────────────────────────────────
class CreateSourceBody(BaseModel):
    url: str
    force: bool = False

@app.get("/sources", tags=["sources"])
async def list_sources():
    """List known sources and stats."""
    store = VectorStore()
    return await store.list_sources()

@app.post("/sources", tags=["sources"])
async def create_source(body: CreateSourceBody):
    """Scrape and ingest a new URL."""
    manager = SitekickCrawlManager()
    url = body.url.strip()
    if not url.startswith(("http://", "https://")):
        url = "https://" + url
    
    # Run crawl
    result = await manager.run(url)
    return result

# ── Provider Endpoint ─────────────────────────────────────────
@app.get("/provider", tags=["system"])
async def provider():
    """Return current LLM provider info for UI."""
    return {
        "provider": settings.LLM_PROVIDER,
        "model": settings.OLLAMA_MODEL if settings.LLM_PROVIDER == "ollama" else settings.GEMINI_MODEL,
        "display": f"{settings.LLM_PROVIDER.capitalize()} ({settings.OLLAMA_MODEL if settings.LLM_PROVIDER == 'ollama' else settings.GEMINI_MODEL})"
    }

# ── Session Endpoints ──────────────────────────────────────────
@app.get("/chat/sessions", tags=["chat"])
async def list_sessions():
    """List all chat sessions from the vault."""
    return vault_service.get_vault_data()

@app.get("/chat/sessions/{session_id}", tags=["chat"])
async def get_session(session_id: str):
    """Get details for a specific session."""
    session = vault_service.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    return session

# ── Collection Management ─────────────────────────────────────
@app.delete("/collection", tags=["system"])
async def clear_collection():
    """Reset vector DB."""
    store = VectorStore()
    ok = await store.clear_all()
    return {"ok": ok, "message": "Collection cleared" if ok else "Clear failed"}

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
    return {"message": "Welcome to Sitekick 🧭"}

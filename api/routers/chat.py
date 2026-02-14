"""Chat router: POST /chat/ask."""

import asyncio
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

router = APIRouter()


class ChatMessage(BaseModel):
    role: str  # "user" | "assistant"
    content: str


class AskBody(BaseModel):
    source_url: str
    question: str
    chat_history: list[ChatMessage] | None = None
    session_id: str | None = None


def _run_ask(question: str, source_url: str | None, chat_history: list[dict], session_id: str | None) -> str:
    """Synchronous call to rag_chain.ask. Run in thread."""
    from src.rag_chain import ask as rag_ask
    return rag_ask(
        question,
        source_url=source_url or None,
        chat_history=chat_history or None,
        session_id=session_id,
    )


@router.post("/ask")
async def ask(body: AskBody):
    """Ask a question about an indexed source."""
    if not body.question or not body.question.strip():
        raise HTTPException(status_code=400, detail="question is required")
    history = []
    if body.chat_history:
        for m in body.chat_history:
            history.append({"role": m.role, "content": m.content})
    source_url = body.source_url.strip() or None
    try:
        answer = await asyncio.to_thread(
            _run_ask,
            body.question.strip(),
            source_url,
            history,
            body.session_id,
        )
        return {"answer": answer}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/sessions")
async def get_sessions():
    """Get recent chat sessions for the Pulse Stream."""
    try:
        from src.vault import get_vault_data
        return get_vault_data()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/sessions/{session_id}")
async def get_session(session_id: str):
    """Get a specific chat session's full history."""
    try:
        from src.vault import get_session as vault_get_session
        sess = vault_get_session(session_id)
        if not sess:
            raise HTTPException(status_code=404, detail="Session not found")
        return sess
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

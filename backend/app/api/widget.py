from fastapi import APIRouter
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
import json
import logging
from app.graph.builder import sitekick_graph

router = APIRouter()
logger = logging.getLogger(__name__)

class WidgetChatRequest(BaseModel):
    query: str
    session_id: str
    site_id: str
    context: dict = {}

@router.post("/v1/chat")
async def chat_stream(request: WidgetChatRequest):
    """
    Stream chat response for the Widget.
    """
    async def event_generator():
        # Construct initial state
        initial_state = {
            "user_message": request.query,
            "conversation_history": [], # In real app, load from DB using session_id
            "metadata": {
                "site_id": request.site_id,
                "source": "widget",
                "context": request.context
            },
            # Default metrics/lead info to ensure schema validity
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
        }

        config = {"configurable": {"thread_id": request.session_id}}
        
        streamed_len = 0
        
        try:
            # Stream events from the graph
            # Standardizing on v1 events for compatibility
            async for event in sitekick_graph.astream_events(initial_state, config=config, version="v1"):
                kind = event["event"]
                name = event["name"]
                
                # 1. Routing Info (from Navigator)
                if kind == "on_chain_end" and name == "navigate":
                    output = event["data"]["output"]
                    if output and "next_agent" in output:
                         yield f"data: {json.dumps({'route': output['next_agent']})}\n\n"

                # 2. Text Streaming (Researcher LLM)
                if kind == "on_chat_model_stream":
                    chunk = event["data"]["chunk"]
                    if hasattr(chunk, "content") and chunk.content:
                        content = chunk.content
                        streamed_len += len(content)
                        yield f"data: {json.dumps({'text': content})}\n\n"

                # 3. Final Answer / Appended Text (Closer)
                if kind == "on_chain_end" and name == "closer":
                    output = event["data"]["output"]
                    if output and "closer_response" in output:
                        full_response = output["closer_response"]
                        # Calculate if any text was added (e.g. CTA) that wasn't streamed
                        if len(full_response) > streamed_len:
                            remaining = full_response[streamed_len:]
                            if remaining:
                                yield f"data: {json.dumps({'text': remaining})}\n\n"
                                streamed_len += len(remaining)

        except Exception as e:
            logger.error(f"Streaming error: {e}")
            yield f"data: {json.dumps({'error': str(e)})}\n\n"
        
        yield "data: [DONE]\n\n"

    return StreamingResponse(event_generator(), media_type="text/event-stream")

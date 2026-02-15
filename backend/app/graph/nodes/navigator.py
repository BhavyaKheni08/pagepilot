"""
Navigator Node — Orchestration Layer
====================================
Analyzes user intent and routes to the appropriate agent.
"""

import logging
from typing import Literal, Any
from pydantic import BaseModel, Field

from app.utils.llm import get_chat_model
from app.graph.state import SitekickState

logger = logging.getLogger(__name__)

class NavigatorOutput(BaseModel):
    """Structured output from the Navigator Agent."""
    intent: Literal["informational", "transactional", "greeting", "off_topic"]
    confidence: float = Field(description="Confidence score between 0.0 and 1.0")
    user_intent_score: int = Field(description="Score 0-100 indicating conversion readiness")
    reasoning: str = Field(description="Brief explanation of the classification")

async def navigator_node(state: SitekickState) -> dict[str, Any]:
    """
    Classify the user's intent and decide the next agent.
    """
    user_message = state.get("user_message", "")
    current_score = state.get("session_metrics", {}).get("user_intent_score", 0)
    
    system_prompt = (
        "You are the Navigator for Sitekick, an autonomous site representative.\n"
        "Your job is to classify the user's intent and route them to the right agent.\n"
        "\n"
        "VALID INTENTS:\n"
        "- 'informational': General questions about the product or company.\n"
        "- 'transactional': User wants to buy, sign up, or pricing info.\n"
        "- 'greeting': Hello, hi, etc.\n"
        "- 'off_topic': Anything not related to the site.\n"
        "\n"
        "AGENTS:\n"
        "- 'researcher': For questions about the product, features, pricing, or general info.\n"
        "- 'closer': ONLY if the user explicitly wants to buy, sign up, or talk to sales NOW.\n"
        "\n"
        "SCORING:\n"
        f"- Current Intent Score: {current_score}/100\n"
        "- Increase score if user asks about pricing, comparison, or implementation.\n"
        "- Set score > 75 ONLY for direct buying signals (e.g., 'where do I sign', 'I want the enterprise plan').\n"
        "\n"
        "OUTPUT JSON with keys: intent, confidence, user_intent_score, reasoning."
    )
    
    # Get LLM (force JSON mode)
    llm = get_chat_model(json_mode=True)
    
    from langchain_core.prompts import ChatPromptTemplate
    from langchain_core.output_parsers import JsonOutputParser
    
    parser = JsonOutputParser(pydantic_object=NavigatorOutput)
    
    prompt = ChatPromptTemplate.from_messages([
        ("system", system_prompt),
        ("user", "{input}")
    ])
    
    chain = prompt | llm | parser
    
    try:
        logger.info(f"Navigator │ Classifying message: {user_message}")
        result = await chain.ainvoke({"input": user_message})
        parsed = NavigatorOutput(**result)
        
        # Routing Logic
        if parsed.user_intent_score > 75 and parsed.intent == "transactional":
            next_node = "closer"
        else:
            next_node = "researcher"
            
        # Update Session Metrics
        metrics = state.get("session_metrics", {}).copy()
        metrics["user_intent_score"] = max(current_score, parsed.user_intent_score)
        
        logger.info(f"Navigator │ Intent: {parsed.intent} │ Score: {metrics['user_intent_score']} │ Next: {next_node}")
        
        return {
            "intent": parsed.intent,
            "confidence": parsed.confidence,
            "next_agent": next_node,
            "session_metrics": metrics,
            "status": "in_progress"
        }
        
    except Exception as e:
        logger.error(f"Navigator Error: {e}")
        return {
            "intent": "informational",
            "confidence": 0.0,
            "next_agent": "researcher",
            "status": "error"
        }

"""
LangGraph Node Functions
========================
Each function is a LangGraph node. It receives the shared
PagePilotState, performs work, and returns a partial state update.
"""

from __future__ import annotations

from .state import PagePilotState


# ── Node: Navigate ──────────────────────────────────────────
async def navigate(state: PagePilotState) -> dict:
    """
    Classify the user's intent and decide the next agent.
    Updates: intent, confidence, next_agent
    """
    # TODO: wire NavigatorAgent
    return {
        "intent": "info_request",
        "confidence": 0.0,
        "next_agent": "researcher",
        "status": "in_progress",
    }


# ── Node: Research ──────────────────────────────────────────
async def research(state: PagePilotState) -> dict:
    """
    Retrieve relevant content from pgvector and draft a response.
    Updates: research_results, draft_response
    """
    # TODO: wire ResearcherAgent
    return {
        "research_results": {},
        "draft_response": "",
        "status": "in_progress",
    }


# ── Node: Close ─────────────────────────────────────────────
async def close(state: PagePilotState) -> dict:
    """
    Drive the conversation toward a conversion goal.
    Updates: draft_response
    """
    # TODO: wire CloserAgent
    return {
        "draft_response": "",
        "status": "in_progress",
    }


# ── Node: Verify ────────────────────────────────────────────
async def verify(state: PagePilotState) -> dict:
    """
    Validate the draft response for accuracy and compliance.
    Updates: verified_response, verification_issues, status
    """
    # TODO: wire VerifierAgent
    return {
        "verified_response": state.get("draft_response", ""),
        "verification_issues": [],
        "status": "completed",
    }

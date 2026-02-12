"""
PagePilot Graph — Node sub-package
====================================
Re-exports all LangGraph node functions for clean imports.

Node functions:
  - navigate      → intent classification & routing
  - research      → RAG retrieval & answer drafting
  - closer_node   → conversion scoring & CTA logic
  - verifier_node → three-check quality control
"""

# Legacy nodes (navigate + research) live in the parent graph package
# to avoid circular imports; we re-export them here for convenience.
from backend.app.graph.nodes.closer import closer_node    # noqa: F401
from backend.app.graph.nodes.verifier import verifier_node  # noqa: F401


# Navigate and research are defined below (migrated from the flat nodes.py)
# so that builder.py can import everything from one place.

from backend.app.graph.state import PagePilotState


async def navigate(state: PagePilotState) -> dict:
    """
    Classify the user's intent and decide the next agent.
    Updates: intent, confidence, next_agent
    """
    # TODO: wire NavigatorAgent with LLM-based classification
    return {
        "intent": "info_request",
        "confidence": 0.0,
        "next_agent": "researcher",
        "status": "in_progress",
    }


async def research(state: PagePilotState) -> dict:
    """
    Retrieve relevant content from pgvector and draft a response.
    Respects ``correction_instruction`` from the Verifier for
    retry loops.

    Updates: retrieved_chunks, research_results, draft_response
    """
    correction = state.get("correction_instruction", "")
    if correction:
        # On retry, the Verifier told us what to fix
        # TODO: Use correction_instruction to refine the query / response
        pass

    # TODO: wire ResearcherAgent with vector search + LLM synthesis
    return {
        "retrieved_chunks": [],
        "research_results": {},
        "draft_response": "",
        "status": "in_progress",
    }

"""
PagePilot — LangGraph Builder
================================
Assembles the full multi-agent state-machine:

    ┌──────────┐
    │ Navigate │
    └────┬─────┘
         │  (route by intent)
    ┌────▼──────┐
    │ Research  │◄──────────────────────────┐
    └────┬──────┘                           │
         │                                  │ correction loop
    ┌────▼──────┐                           │ (max 2 retries)
    │  Closer   │                           │
    └────┬──────┘                           │
         │                                  │
    ┌────▼──────┐    fail + instruction     │
    │ Verifier  │───────────────────────────┘
    └────┬──────┘
         │ pass
       [END]

Edges
─────
  navigate  → research | closer       (conditional — based on intent)
  research  → closer
  closer    → verifier
  verifier  → END | research           (conditional — approved?)
"""

from __future__ import annotations

import logging
from typing import Any, Literal

from langgraph.graph import END, StateGraph

from backend.app.graph.state import PagePilotState

# ── Node imports ────────────────────────────────────────────
# We import from the *original* flat nodes file for navigate/research
# and from the new nodes/ sub-package for closer/verifier.
from backend.app.graph.nodes import navigate, research
from backend.app.graph.nodes.closer import closer_node
from backend.app.graph.nodes.verifier import verifier_node

logger = logging.getLogger(__name__)


# ─────────────────────────────────────────────────────────────
# Routing functions (used as conditional edges)
# ─────────────────────────────────────────────────────────────

def _route_after_navigate(state: PagePilotState) -> str:
    """
    After the Navigator classifies intent, choose the next node.
    Defaults to ``research`` for informational queries.
    """
    next_agent = state.get("next_agent", "researcher")

    if next_agent in ("closer", "close"):
        return "closer"

    # Everything else goes to research first
    return "research"


def _route_after_verifier(state: PagePilotState) -> Literal["research", "__end__"]:
    """
    If the Verifier rejected the draft **and** retries remain,
    route back to ``research``.  Otherwise go to END.
    """
    verification = state.get("verification", {})
    approved = verification.get("approved", True)
    next_agent = state.get("next_agent", "end")

    if not approved and next_agent == "researcher":
        logger.info("Graph │ routing back to RESEARCH for correction.")
        return "research"

    return END


# ─────────────────────────────────────────────────────────────
# Graph builder
# ─────────────────────────────────────────────────────────────

def build_graph() -> StateGraph:
    """
    Construct and compile the PagePilot LangGraph.

    Returns
    -------
    CompiledStateGraph
        Ready-to-invoke graph.
    """
    graph = StateGraph(PagePilotState)

    # ── Register nodes ──────────────────────────────────────
    graph.add_node("navigate", navigate)
    graph.add_node("research", research)
    graph.add_node("closer", closer_node)
    graph.add_node("verifier", verifier_node)

    # ── Entry point ─────────────────────────────────────────
    graph.set_entry_point("navigate")

    # ── Edges ───────────────────────────────────────────────
    # Navigate → conditional branch
    graph.add_conditional_edges(
        "navigate",
        _route_after_navigate,
        {
            "research": "research",
            "closer": "closer",
        },
    )

    # Research → Closer (always)
    graph.add_edge("research", "closer")

    # Closer → Verifier (always)
    graph.add_edge("closer", "verifier")

    # Verifier → conditional branch (pass → END, fail → research)
    graph.add_conditional_edges(
        "verifier",
        _route_after_verifier,
        {
            "research": "research",
            END: END,
        },
    )

    compiled = graph.compile()
    logger.info("PagePilot graph compiled successfully.")
    return compiled


# ── Singleton (import-friendly) ─────────────────────────────
pagepilot_graph = build_graph()

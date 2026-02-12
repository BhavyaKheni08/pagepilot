"""
Navigator Agent
===============
Routes user intent to the correct downstream agent or sub-graph.
Acts as the orchestrator / dispatcher for incoming queries.
"""

from __future__ import annotations

from typing import Any


class NavigatorAgent:
    """
    Analyses the user's message, classifies intent, and decides
    which specialist agent (Researcher, Closer) should handle
    the request next.
    """

    def __init__(self, llm: Any) -> None:
        self.llm = llm

    async def classify_intent(self, user_message: str) -> dict:
        """
        Returns a dict with at least:
          - intent: str          (e.g. "info_request", "purchase", "support")
          - confidence: float    (0-1)
          - next_agent: str      (e.g. "researcher", "closer")
        """
        # TODO: implement LLM-based intent classification
        raise NotImplementedError("NavigatorAgent.classify_intent")

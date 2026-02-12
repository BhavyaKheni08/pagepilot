"""
Closer Agent
============
Drives the conversation toward conversion / goal completion
(e.g. booking a demo, signing up, making a purchase).
"""

from __future__ import annotations

from typing import Any


class CloserAgent:
    """
    Uses persuasion-aware prompting to guide the user toward
    a conversion action while remaining helpful and ethical.
    """

    def __init__(self, llm: Any) -> None:
        self.llm = llm

    async def close(self, conversation_history: list[dict], goal: str) -> dict:
        """
        Returns:
          - response: str        (next message to the user)
          - cta_triggered: bool  (whether a call-to-action was presented)
        """
        # TODO: implement closing logic
        raise NotImplementedError("CloserAgent.close")

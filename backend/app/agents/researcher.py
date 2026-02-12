"""
Researcher Agent
================
Retrieves relevant information from the pgvector knowledge base
and synthesizes an answer grounded in the site's content.
"""

from __future__ import annotations

from typing import Any


class ResearcherAgent:
    """
    Performs RAG (Retrieval-Augmented Generation) against the
    pgvector store and returns a grounded, cited response.
    """

    def __init__(self, llm: Any, vector_store: Any) -> None:
        self.llm = llm
        self.vector_store = vector_store

    async def research(self, query: str, top_k: int = 5) -> dict:
        """
        Returns:
          - answer: str
          - sources: list[dict]  (page URL, chunk text, similarity score)
        """
        # TODO: implement vector similarity search + LLM synthesis
        raise NotImplementedError("ResearcherAgent.research")

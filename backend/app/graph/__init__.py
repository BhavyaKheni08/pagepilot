"""
Sitekick Graph
===============
LangGraph state machine definition, node implementations,
and the compiled graph for the multi-agent orchestration
pipeline.

Public API
----------
  from backend.app.graph.builder import sitekick_graph

  result = await sitekick_graph.ainvoke({
      "user_message": "How much does your enterprise plan cost?",
  })
"""

from .state import SitekickState, SessionMetrics, LeadInfo, VerificationResult  # noqa: F401

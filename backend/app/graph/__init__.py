"""
PagePilot Graph
===============
LangGraph state machine definition, node implementations,
and the compiled graph for the multi-agent orchestration
pipeline.

Public API
----------
  from backend.app.graph.builder import pagepilot_graph

  result = await pagepilot_graph.ainvoke({
      "user_message": "How much does your enterprise plan cost?",
  })
"""

from .state import PagePilotState, SessionMetrics, LeadInfo, VerificationResult  # noqa: F401

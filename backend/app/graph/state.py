"""
LangGraph State Definition
==========================
Defines the shared state schema that flows through every node
in the PagePilot agent graph, including conversion metrics
and verification tracking.
"""

from __future__ import annotations

from typing import Any, Literal, Optional

from pydantic import BaseModel, Field
from typing_extensions import TypedDict


# ─────────────────────────────────────────────────────────────
# Pydantic models for structured sub-state
# ─────────────────────────────────────────────────────────────

class LeadInfo(BaseModel):
    """Captured lead data from the Closer agent."""
    email: Optional[str] = None
    name: Optional[str] = None
    is_business_email: bool = False
    is_priority: bool = False


class SessionMetrics(BaseModel):
    """
    Tracks user engagement signals across the conversation.
    Used by the Closer to decide CTA intensity.
    """
    user_intent_score: int = Field(default=0, ge=0, description="Cumulative conversion-readiness score")
    feature_questions: int = Field(default=0, ge=0)
    pricing_questions: int = Field(default=0, ge=0)
    competitor_comparisons: int = Field(default=0, ge=0)
    signup_signals: int = Field(default=0, ge=0)
    turns: int = Field(default=0, ge=0)
    cta_triggered: bool = False
    cta_type: Optional[Literal["soft_pivot", "hard_cta"]] = None


class VerificationResult(BaseModel):
    """Output from the Verifier's three-check pipeline."""
    approved: bool = False
    groundedness_pass: bool = False
    intent_alignment_pass: bool = False
    style_check_pass: bool = False
    issues: list[str] = Field(default_factory=list)
    correction_instruction: Optional[str] = None
    retry_count: int = Field(default=0, ge=0)


# ─────────────────────────────────────────────────────────────
# LangGraph shared state
# ─────────────────────────────────────────────────────────────

class PagePilotState(TypedDict, total=False):
    """
    Shared state passed between LangGraph nodes.

    Core Fields
    -----------
    user_message          : latest message from the end-user
    conversation_history  : full conversation context
    intent                : classified user intent (set by Navigator)
    confidence            : intent classification confidence
    next_agent            : which agent should handle the next step

    Research Fields
    ---------------
    retrieved_chunks      : raw chunks from vector search
    research_results      : structured output from Researcher
    draft_response        : proposed response before verification

    Closer Fields
    -------------
    session_metrics       : SessionMetrics dict — conversion scoring
    lead_info             : LeadInfo dict — captured lead data
    closer_response       : final response after Closer processing

    Verifier Fields
    ---------------
    verification          : VerificationResult dict
    verified_response     : final response after Verifier approval
    correction_instruction: instruction sent back to Researcher on fail

    Meta
    ----
    status                : pipeline status
    error                 : error message if something went wrong
    metadata              : arbitrary metadata for debugging
    """

    # ── Core ────────────────────────────────────────────────
    user_message: str
    conversation_history: list[dict]
    intent: str
    confidence: float
    next_agent: str

    # ── Research ────────────────────────────────────────────
    retrieved_chunks: list[dict]
    research_results: dict
    draft_response: str

    # ── Closer ──────────────────────────────────────────────
    session_metrics: dict          # serialised SessionMetrics
    lead_info: dict                # serialised LeadInfo
    closer_response: str

    # ── Verifier ────────────────────────────────────────────
    verification: dict             # serialised VerificationResult
    verified_response: str
    correction_instruction: str

    # ── Meta ────────────────────────────────────────────────
    status: Literal["in_progress", "completed", "error"]
    error: str | None
    metadata: dict[str, Any]

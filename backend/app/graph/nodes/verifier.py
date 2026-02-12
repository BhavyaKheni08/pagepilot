"""
Verifier Node — Quality-Control Layer
=======================================
Three-check "Critic" pipeline that validates every draft
response before it reaches the end-user.

Checks
──────
1. **Groundedness**      — Is every claim backed by a retrieved chunk?
2. **Intent Alignment**  — Does the response answer what the user asked?
3. **Style Check**       — Is the tone professional and on-brand?

If any check fails the state is routed back to the Researcher
with a specific ``correction_instruction``.  A hard cap of
**MAX_RETRIES = 2** prevents infinite correction loops.
"""

from __future__ import annotations

import logging
from typing import Any

from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import JsonOutputParser

from config.settings import settings
from backend.app.graph.state import PagePilotState, VerificationResult

logger = logging.getLogger(__name__)

# ── Constants ────────────────────────────────────────────────
MAX_RETRIES = 2


# ─────────────────────────────────────────────────────────────
# LLM factory  (mirrors the provider toggle in settings)
# ─────────────────────────────────────────────────────────────
def _get_verifier_llm():
    """
    Return the correct LangChain chat model for the Verifier.
    Uses a lower temperature so the critic is deterministic.
    """
    provider = settings.LLM_PROVIDER.lower()

    if provider == "openai":
        from langchain_openai import ChatOpenAI
        return ChatOpenAI(
            model=settings.OPENAI_MODEL,
            api_key=settings.OPENAI_API_KEY,
            base_url=settings.OPENAI_BASE_URL,
            temperature=0.0,
        )

    if provider == "anthropic":
        from langchain_community.chat_models import ChatAnthropic
        return ChatAnthropic(
            model=settings.ANTHROPIC_MODEL,
            anthropic_api_key=settings.ANTHROPIC_API_KEY,
            temperature=0.0,
        )

    if provider == "ollama":
        from langchain_community.chat_models import ChatOllama
        return ChatOllama(
            model=settings.OLLAMA_MODEL,
            base_url=settings.OLLAMA_BASE_URL,
            temperature=0.0,
        )

    raise ValueError(f"Unsupported LLM_PROVIDER: {provider}")


# ─────────────────────────────────────────────────────────────
# Verification prompt
# ─────────────────────────────────────────────────────────────
VERIFIER_SYSTEM_PROMPT = """\
You are the Quality-Control Critic for an AI site representative called PagePilot.
Your job is to evaluate a DRAFT RESPONSE against the SOURCE CHUNKS that were
retrieved from the knowledge base, and the ORIGINAL USER QUESTION.

Perform THREE independent checks and return a JSON object (no markdown fences):

{{
  "groundedness": {{
    "pass": true | false,
    "reason": "..."
  }},
  "intent_alignment": {{
    "pass": true | false,
    "reason": "..."
  }},
  "style_check": {{
    "pass": true | false,
    "reason": "..."
  }},
  "overall_approved": true | false,
  "correction_instruction": "If overall_approved is false, provide a SPECIFIC, \
actionable instruction for the Researcher to fix the response. Otherwise null."
}}

### Check Definitions

1. **Groundedness** — Every factual claim in the DRAFT must be explicitly
   supported by at least one SOURCE CHUNK. If the draft contains information
   that is NOT in the chunks, this check FAILS.

2. **Intent Alignment** — The DRAFT must directly and fully answer the
   USER QUESTION. If it is off-topic, partial, or evasive, this check FAILS.

3. **Style Check** — The tone must be professional, helpful, and representative
   of a brand's website assistant. No slang, no sarcasm, no excessive emojis,
   no hallucinated product names. If the tone is off, this check FAILS.

Return ONLY the JSON object. No preamble, no explanation outside the JSON.
"""

VERIFIER_HUMAN_TEMPLATE = """\
### USER QUESTION
{user_message}

### SOURCE CHUNKS
{chunks_text}

### DRAFT RESPONSE
{draft_response}
"""


# ─────────────────────────────────────────────────────────────
# Helper: format chunks for the prompt
# ─────────────────────────────────────────────────────────────
def _format_chunks(chunks: list[dict]) -> str:
    """
    Serialise retrieved chunks into a numbered list for the
    verification prompt.
    """
    if not chunks:
        return "(no source chunks available)"

    parts: list[str] = []
    for i, chunk in enumerate(chunks, 1):
        text = chunk.get("text", chunk.get("content", ""))
        url = chunk.get("source_url", chunk.get("url", "unknown"))
        parts.append(f"[{i}] (source: {url})\n{text}")
    return "\n\n".join(parts)


# ─────────────────────────────────────────────────────────────
# LangGraph node
# ─────────────────────────────────────────────────────────────
async def verifier_node(state: PagePilotState) -> dict[str, Any]:
    """
    LangGraph node — Verifier.

    Reads ``draft_response``, ``retrieved_chunks``, and
    ``user_message``.  Runs three LLM-based checks and returns:
      - ``verification``          : VerificationResult dict
      - ``verified_response``     : approved response (or empty)
      - ``correction_instruction``: sent back to Researcher on fail
      - ``next_agent``            : "researcher" on fail, "end" on pass
      - ``status``                : "completed" on pass, "in_progress" on retry
    """
    draft: str = state.get("draft_response", "")
    user_message: str = state.get("user_message", "")
    chunks: list[dict] = state.get("retrieved_chunks", [])

    # ── Hydrate previous verification (for retry tracking) ──
    raw_verif = state.get("verification")
    prev = VerificationResult(**raw_verif) if raw_verif else VerificationResult()
    retry_count = prev.retry_count

    # ── Guard: max retries reached — approve as-is ──────────
    if retry_count >= MAX_RETRIES:
        logger.warning(
            "Verifier │ MAX_RETRIES (%d) reached — force-approving draft.",
            MAX_RETRIES,
        )
        result = VerificationResult(
            approved=True,
            groundedness_pass=True,
            intent_alignment_pass=True,
            style_check_pass=True,
            issues=["Force-approved after max retries."],
            retry_count=retry_count,
        )
        return {
            "verification": result.model_dump(),
            "verified_response": draft,
            "correction_instruction": "",
            "next_agent": "end",
            "status": "completed",
        }

    # ── Handle empty draft edge-case ────────────────────────
    if not draft.strip():
        result = VerificationResult(
            approved=False,
            issues=["Draft response is empty."],
            correction_instruction="The draft response is empty. Generate a helpful answer.",
            retry_count=retry_count + 1,
        )
        return {
            "verification": result.model_dump(),
            "verified_response": "",
            "correction_instruction": result.correction_instruction,
            "next_agent": "researcher",
            "status": "in_progress",
        }

    # ── Build the verification prompt ───────────────────────
    chunks_text = _format_chunks(chunks)

    prompt = ChatPromptTemplate.from_messages([
        ("system", VERIFIER_SYSTEM_PROMPT),
        ("human", VERIFIER_HUMAN_TEMPLATE),
    ])

    chain = prompt | _get_verifier_llm() | JsonOutputParser()

    try:
        verdict: dict = await chain.ainvoke({
            "user_message": user_message,
            "chunks_text": chunks_text,
            "draft_response": draft,
        })
    except Exception as exc:
        logger.error("Verifier LLM call failed: %s", exc, exc_info=True)
        # On LLM failure, pass through to avoid blocking the pipeline
        result = VerificationResult(
            approved=True,
            groundedness_pass=True,
            intent_alignment_pass=True,
            style_check_pass=True,
            issues=[f"Verifier LLM error — auto-approved: {exc}"],
            retry_count=retry_count,
        )
        return {
            "verification": result.model_dump(),
            "verified_response": draft,
            "correction_instruction": "",
            "next_agent": "end",
            "status": "completed",
        }

    # ── Parse LLM verdict ──────────────────────────────────
    g_pass = verdict.get("groundedness", {}).get("pass", True)
    i_pass = verdict.get("intent_alignment", {}).get("pass", True)
    s_pass = verdict.get("style_check", {}).get("pass", True)
    approved = verdict.get("overall_approved", g_pass and i_pass and s_pass)
    correction = verdict.get("correction_instruction") or ""

    issues: list[str] = []
    if not g_pass:
        reason = verdict.get("groundedness", {}).get("reason", "Ungrounded claims detected.")
        issues.append(f"[Groundedness] {reason}")
    if not i_pass:
        reason = verdict.get("intent_alignment", {}).get("reason", "Response off-topic.")
        issues.append(f"[Intent Alignment] {reason}")
    if not s_pass:
        reason = verdict.get("style_check", {}).get("reason", "Tone issues detected.")
        issues.append(f"[Style] {reason}")

    result = VerificationResult(
        approved=approved,
        groundedness_pass=g_pass,
        intent_alignment_pass=i_pass,
        style_check_pass=s_pass,
        issues=issues,
        correction_instruction=correction if not approved else None,
        retry_count=retry_count + (0 if approved else 1),
    )

    if approved:
        logger.info("Verifier │ APPROVED │ retries_used=%d", retry_count)
        return {
            "verification": result.model_dump(),
            "verified_response": draft,
            "correction_instruction": "",
            "next_agent": "end",
            "status": "completed",
        }
    else:
        logger.warning(
            "Verifier │ REJECTED │ issues=%s │ retry=%d/%d",
            issues, retry_count + 1, MAX_RETRIES,
        )
        return {
            "verification": result.model_dump(),
            "verified_response": "",
            "correction_instruction": correction,
            "next_agent": "researcher",
            "status": "in_progress",
        }

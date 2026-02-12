"""
Closer Node — Conversion Layer
================================
Scores user intent across the session, dynamically decides
CTA intensity, and captures lead information when appropriate.

Scoring weights
───────────────
  Feature Question      +10
  Pricing Question      +25
  Competitor Comparison +30
  Sign-up Intent        +50

Response tiers
──────────────
  Score < 40      → Factual answer only (pass-through)
  Score 40–69     → Soft Pivot — append a helpful "hook"
  Score ≥ 70      → Hard CTA  — intercept with a pitch + lead capture
"""

from __future__ import annotations

import logging
import re
from typing import Any

from backend.app.graph.state import (
    LeadInfo,
    PagePilotState,
    SessionMetrics,
)

logger = logging.getLogger(__name__)

# ─────────────────────────────────────────────────────────────
# Intent-signal keywords (lowercase)
# ─────────────────────────────────────────────────────────────
SIGNAL_KEYWORDS: dict[str, list[str]] = {
    "feature": [
        "feature", "capability", "functionality", "integration",
        "support", "can it", "does it", "how does", "what can",
        "able to", "possible to",
    ],
    "pricing": [
        "price", "pricing", "cost", "plan", "tier", "subscription",
        "free trial", "discount", "enterprise", "quote", "billing",
        "how much", "affordable",
    ],
    "competitor": [
        "vs", "versus", "compared to", "competitor", "alternative",
        "better than", "switch from", "migrate from", "difference between",
    ],
    "signup": [
        "sign up", "signup", "register", "get started", "start trial",
        "demo", "book a demo", "schedule", "contact sales", "onboard",
        "buy", "purchase", "subscribe", "try it",
    ],
}

SCORE_WEIGHTS: dict[str, int] = {
    "feature": 10,
    "pricing": 25,
    "competitor": 30,
    "signup": 50,
}

# ── Thresholds ──────────────────────────────────────────────
SOFT_PIVOT_MIN = 40
HARD_CTA_MIN = 70

# ── Generic email domains (for business-email detection) ────
GENERIC_EMAIL_DOMAINS: set[str] = {
    "gmail.com", "yahoo.com", "yahoo.in", "outlook.com",
    "hotmail.com", "live.com", "aol.com", "icloud.com",
    "mail.com", "protonmail.com", "proton.me", "zoho.com",
    "yandex.com", "gmx.com", "gmx.net", "tutanota.com",
    "fastmail.com", "hey.com", "me.com", "msn.com",
    "rediffmail.com",
}

EMAIL_REGEX = re.compile(
    r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}"
)


# ─────────────────────────────────────────────────────────────
# Utilities
# ─────────────────────────────────────────────────────────────
def classify_signals(message: str) -> dict[str, bool]:
    """
    Return which signal categories are present in *message*.
    """
    lower = message.lower()
    return {
        cat: any(kw in lower for kw in keywords)
        for cat, keywords in SIGNAL_KEYWORDS.items()
    }


def update_metrics(
    metrics: SessionMetrics,
    signals: dict[str, bool],
) -> SessionMetrics:
    """
    Increment counters and recalculate the cumulative score.
    Returns a *new* SessionMetrics (immutable update).
    """
    data = metrics.model_dump()

    if signals.get("feature"):
        data["feature_questions"] += 1
    if signals.get("pricing"):
        data["pricing_questions"] += 1
    if signals.get("competitor"):
        data["competitor_comparisons"] += 1
    if signals.get("signup"):
        data["signup_signals"] += 1

    data["turns"] += 1

    # Recalculate score from scratch (cumulative across session)
    data["user_intent_score"] = (
        data["feature_questions"]      * SCORE_WEIGHTS["feature"]
        + data["pricing_questions"]    * SCORE_WEIGHTS["pricing"]
        + data["competitor_comparisons"] * SCORE_WEIGHTS["competitor"]
        + data["signup_signals"]       * SCORE_WEIGHTS["signup"]
    )

    return SessionMetrics(**data)


def extract_email(text: str) -> str | None:
    """Return the first email address found in *text*, or None."""
    match = EMAIL_REGEX.search(text)
    return match.group(0) if match else None


def is_business_email(email: str) -> bool:
    """
    Returns True if the email domain is NOT in the generic
    consumer-email list (i.e. it's a corporate / business domain).
    """
    domain = email.rsplit("@", 1)[-1].lower()
    return domain not in GENERIC_EMAIL_DOMAINS


# ─────────────────────────────────────────────────────────────
# Soft-pivot hooks (rotated per turn to avoid repetition)
# ─────────────────────────────────────────────────────────────
SOFT_HOOKS: list[str] = [
    "💡 *Most teams like yours find **{feature}** particularly impactful — "
    "would you like a deeper dive?*",

    "🔍 *Curious how this compares for your use-case?  "
    "I can pull up a quick feature breakdown if you'd like.*",

    "📊 *Teams that asked similar questions saw a **{metric}** improvement "
    "after switching — happy to share the details!*",

    "🚀 *We actually have a tailored solution for exactly this — "
    "want me to walk you through it?*",
]

# ─────────────────────────────────────────────────────────────
# Hard CTA template (Markdown formatted for chat widget)
# ─────────────────────────────────────────────────────────────
HARD_CTA_TEMPLATE = """\
---

### 🎯 Ready to see it in action?

Based on everything we've discussed, I think a **personalised demo** \
would answer all your remaining questions in under 15 minutes.

> **Here's what you'll get:**
> - A walkthrough tailored to *your* workflow
> - Live Q&A with a product specialist
> - A custom pricing proposal (no commitment)

**Just drop your details and we'll set it up:**

| Field | Your Info |
|-------|-----------|
| 📧 Email | *(please reply with your work email)* |
| 👤 Name  | *(optional — so we can personalise)* |

---
"""


# ─────────────────────────────────────────────────────────────
# LangGraph node
# ─────────────────────────────────────────────────────────────
async def closer_node(state: PagePilotState) -> dict[str, Any]:
    """
    LangGraph node — Closer.

    Reads the ``draft_response`` and ``user_message``, scores
    the session, and returns:
      - ``closer_response``  : the (possibly augmented) response
      - ``session_metrics``  : updated scoring dict
      - ``lead_info``        : captured lead data (if any)
      - ``status``           : pipeline status
    """
    user_message: str = state.get("user_message", "")
    draft: str = state.get("draft_response", "")

    # ── Hydrate session metrics (or create fresh) ───────────
    raw_metrics = state.get("session_metrics")
    metrics = (
        SessionMetrics(**raw_metrics)
        if raw_metrics
        else SessionMetrics()
    )

    # ── Hydrate lead info ───────────────────────────────────
    raw_lead = state.get("lead_info")
    lead = LeadInfo(**raw_lead) if raw_lead else LeadInfo()

    # ── 1. Score the current message ────────────────────────
    signals = classify_signals(user_message)
    metrics = update_metrics(metrics, signals)
    score = metrics.user_intent_score

    logger.info(
        "Closer │ score=%d │ signals=%s │ turn=%d",
        score, signals, metrics.turns,
    )

    # ── 2. Check for email in the latest message ────────────
    found_email = extract_email(user_message)
    if found_email:
        lead.email = found_email
        lead.is_business_email = is_business_email(found_email)
        lead.is_priority = lead.is_business_email
        logger.info(
            "Lead captured │ email=%s │ business=%s │ priority=%s",
            lead.email, lead.is_business_email, lead.is_priority,
        )

    # ── 3. Decide response tier ─────────────────────────────
    if score >= HARD_CTA_MIN:
        # Hard CTA — intercept with pitch
        metrics.cta_triggered = True
        metrics.cta_type = "hard_cta"

        closer_response = f"{draft}\n\n{HARD_CTA_TEMPLATE}"
        logger.info("Closer │ tier=HARD_CTA │ score=%d", score)

    elif score >= SOFT_PIVOT_MIN:
        # Soft Pivot — append a hook
        metrics.cta_triggered = True
        metrics.cta_type = "soft_pivot"

        hook_idx = (metrics.turns - 1) % len(SOFT_HOOKS)
        hook = SOFT_HOOKS[hook_idx].format(
            feature="this capability",
            metric="30 %",
        )
        closer_response = f"{draft}\n\n{hook}"
        logger.info("Closer │ tier=SOFT_PIVOT │ score=%d", score)

    else:
        # Factual pass-through
        closer_response = draft
        logger.info("Closer │ tier=FACTUAL │ score=%d", score)

    # ── 4. Return partial state update ──────────────────────
    return {
        "closer_response": closer_response,
        "draft_response": closer_response,   # downstream nodes see the final draft
        "session_metrics": metrics.model_dump(),
        "lead_info": lead.model_dump(),
        "status": "in_progress",
    }

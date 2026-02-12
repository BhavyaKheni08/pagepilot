# PagePilot — System Logic Guide

> **How four AI agents, a vector database, and a self-correction loop turn a static website into a living sales conversation.**

This document provides an in-depth technical explanation of every phase in PagePilot's query lifecycle. It is intended for engineers, contributors, and technical evaluators who want to understand the system's internal mechanics beyond the README's overview.

---

## Table of Contents

1. [System Overview](#1-system-overview)
2. [Phase 1: Ingestion — Crawl4AI to pgvector](#2-phase-1-ingestion)
3. [Phase 2: The Decision — Multi-Factor Intent Scoring](#3-phase-2-the-decision)
4. [Phase 3: The Hybrid Research — Standard RAG & Deep Dive](#4-phase-3-the-hybrid-research)
5. [Phase 4: The Closer's Pivot — Conversion Mechanics](#5-phase-4-the-closers-pivot)
6. [Phase 5: The Verifier's Final Word — Self-Correction Loop](#6-phase-5-the-verifiers-final-word)
7. [State Machine Walkthrough](#7-state-machine-walkthrough)
8. [Error Handling Philosophy](#8-error-handling-philosophy)
9. [Data Flow Diagram](#9-data-flow-diagram)

---

## 1. System Overview

PagePilot is an **autonomous multi-agent site representative** built on a LangGraph state machine. Unlike traditional chatbots that rely on a single prompt-response cycle, PagePilot decomposes each interaction into specialised phases, each handled by a purpose-built agent:

| Agent | File | Responsibility |
|-------|------|----------------|
| **Navigator** | `graph/nodes/__init__.py` | Intent classification and routing |
| **Researcher** | `graph/nodes/__init__.py` | Vector retrieval + LLM synthesis |
| **Closer** | `graph/nodes/closer.py` | Conversion scoring + CTA injection |
| **Verifier** | `graph/nodes/verifier.py` | Quality-control critic (3 checks) |

These agents communicate through a shared `PagePilotState` (defined in `graph/state.py`), a `TypedDict` that carries all context between nodes. Each node function reads from the state, performs its work, and returns a **partial state update** — a dict containing only the keys it changed. LangGraph merges these updates automatically.

---

## 2. Phase 1: Ingestion

### The Pipeline

Before any conversation happens, PagePilot must ingest and learn a website's content. This is a three-stage pipeline:

```
┌──────────────┐     ┌───────────────────┐     ┌──────────────────────┐
│  Crawl4AI    │────▶│  MarkdownChunker  │────▶│  pgvector (HNSW)     │
│  (recursive) │     │  (heading-aware)  │     │  embeddings table    │
└──────────────┘     └───────────────────┘     └──────────────────────┘
```

### Stage 1: Recursive Crawl (`ingestion/crawler.py`)

The `SiteCrawler` class wraps Crawl4AI's `AsyncWebCrawler` with several safety mechanisms:

- **Domain Lock**: The crawler extracts the domain from the seed URL and refuses to follow links to external domains. This prevents runaway crawls that spider across the internet.

- **Depth Control**: Each discovered URL is tagged with a depth level. The default limit is `depth=2`, meaning the crawler follows links two hops from the seed page. This is configurable per-crawl.

- **Path Filtering**: URLs containing path segments like `/login`, `/admin`, `/cart`, `/checkout`, `/wp-admin`, `/search`, and 15+ similar patterns are automatically skipped. These pages rarely contain useful product information and often require authentication.

- **Extension Filtering**: Binary file URLs (`.pdf`, `.png`, `.jpg`, `.mp4`, `.css`, `.js`, etc.) are ignored to avoid processing non-text content.

- **Concurrency Control**: An `asyncio.Semaphore` (default: 5) limits the number of simultaneous requests, preventing the target server from being overwhelmed and the local machine from running out of memory.

**Output**: A list of dicts, each containing `url`, `title`, and `markdown` (the page content converted to clean Markdown by Crawl4AI's built-in converter).

### Stage 2: Semantic Chunking (`ingestion/processor.py`)

The `MarkdownChunker` applies a **two-stage splitting strategy**:

**Stage 2a — Heading-Aware Split**

The `MarkdownHeaderTextSplitter` from LangChain splits the document at heading boundaries (`#`, `##`, `###`). This produces semantically coherent sections — a pricing section stays together, a feature description remains intact. Each split inherits the heading trail as metadata (e.g., `h1: Docs > h2: API > h3: Authentication`).

**Stage 2b — Size-Based Sub-Split**

Any section exceeding the `CHUNK_SIZE` (default: 512 characters) is further split by a `RecursiveCharacterTextSplitter` using a priority list of separators: `\n\n` → `\n` → `. ` → ` ` → `""`. This ensures that splits happen at the most natural boundary possible — paragraph breaks first, then sentence boundaries, then word boundaries.

**The 12.5% Overlap Safety Mechanism**

The sub-splitter uses a `CHUNK_OVERLAP` of 64 characters (~12.5% of 512). This overlap ensures that if a critical sentence falls exactly at a chunk boundary, it will appear in both the trailing end of chunk *N* and the leading start of chunk *N+1*. Without this overlap, a retrieval query seeking that sentence might miss it entirely because neither chunk contains the complete thought.

**Metadata Enrichment**

Every chunk is enriched with:

| Field | Purpose |
|-------|---------|
| `source_url` | Trace back to the original page |
| `title` | Page title (from `<title>` tag or first heading) |
| `chunk_index` | Ordinal position within the page (for reconstruction) |
| `timestamp` | ISO-8601 UTC processing time |
| `headings` | Accumulated heading trail (e.g., `h1: Pricing > h2: Enterprise`) |
| `content_hash` | SHA-256 of the chunk text (for deduplication) |

### Stage 3: Embedding & Storage (`database/vector_store.py`)

The `ContentProcessor` orchestrates embedding and storage:

1. **Embedding**: Chunks are embedded using the configured provider. The factory function `get_embeddings()` dynamically selects:
   - `OpenAIEmbeddings` (for `openai` and `anthropic` providers — Anthropic doesn't offer a native embedding API)
   - `OllamaEmbeddings` (for local `ollama` deployments)

2. **UPSERT with Dedup**: The `VectorStore.upsert_documents()` method uses PostgreSQL's `INSERT ... ON CONFLICT (source_url, content_hash) DO UPDATE`. This means:
   - **First crawl**: All chunks are inserted.
   - **Re-crawl same content**: No duplicates — the `content_hash` prevents identical rows.
   - **Re-crawl updated content**: Changed chunks get a new `content_hash`, so they're inserted alongside the old ones. The old ones can be cleaned up via `delete_by_url()` before a re-crawl.

3. **HNSW Index**: The embedding column is indexed with `hnsw (embedding vector_cosine_ops)` with `m=16, ef_construction=64`. HNSW was chosen over IVFFlat because it supports concurrent reads and writes without requiring periodic re-training, which is critical for a system that ingests content while serving queries.

---

## 3. Phase 2: The Decision

### Intent Classification

When a user sends a message, the **Navigate** node is the entry point. Its job is to determine: *"Is this user browsing for information, or are they ready to buy?"*

The current implementation uses a **keyword-based Multi-Factor Scoring System**. The user's message is scanned against four signal categories:

```python
SIGNAL_KEYWORDS = {
    "feature":    ["feature", "capability", "can it", "how does", ...],  # +10
    "pricing":    ["price", "cost", "plan", "free trial", ...],          # +25
    "competitor": ["vs", "compared to", "better than", ...],             # +30
    "signup":     ["sign up", "demo", "book a demo", "purchase", ...],   # +50
}
```

The weights are intentionally asymmetric:

- **Feature questions (+10)** are the lightest signal — users ask about features during casual browsing.
- **Pricing questions (+25)** indicate deeper interest — they're evaluating whether to invest.
- **Competitor comparisons (+30)** are high-intent — the user is actively comparing solutions, which means they're close to a decision.
- **Sign-up intent (+50)** is the strongest signal — the user has already decided to act.

**Critical detail**: Scores are **cumulative across the session.** A user who asks one feature question (+10) and one pricing question (+25) has a session score of 35. If they then ask a competitor comparison (+30), their score jumps to 65 — crossing into the Soft Pivot tier. This compound scoring models the natural progression of a sales conversation.

### Routing Logic

The `_route_after_navigate()` function in `builder.py` reads the `next_agent` field from the Navigator's output:

- `"researcher"` → Route to the **Research** node (default for informational queries)
- `"closer"` → Fast-track to the **Closer** (for users already expressing purchase intent)

---

## 4. Phase 3: The Hybrid Research

### Standard RAG

For typical queries, the Researcher follows the standard Retrieval-Augmented Generation pattern:

1. **Embed the query**: The user's message is converted to a vector using the same embedding model that was used for ingestion.
2. **Similarity search**: The `VectorStore.similarity_search()` method performs a cosine-similarity lookup against the HNSW index, returning the top-*k* (default: 5) most relevant chunks.
3. **Prompt composition**: The retrieved chunks, along with the user's question and conversation history, are composed into a prompt.
4. **LLM synthesis**: The prompt is sent to the configured LLM, which generates a natural-language response grounded in the retrieved content.

### The Deep Dive (Map-Reduce)

When the system detects a complex, multi-faceted query — for example, *"Compare your Enterprise plan to Competitor X's Pro plan across security, pricing, and support"* — the standard single-pass retrieval may not surface relevant chunks for all sub-topics.

In Map-Reduce mode:

1. **Map**: The query is decomposed into sub-questions (one per facet). Each sub-question is independently embedded and searched against the vector store.
2. **Reduce**: The partial answers are merged by the LLM into a single, cohesive response that addresses every aspect of the original query.

This ensures comprehensive coverage for queries that span multiple knowledge domains within the same site.

### Correction-Aware Retrieval

When the Verifier (Phase 5) rejects a draft response, it sets a `correction_instruction` in the state — for example, *"Remove the claim about '24/7 phone support' — no source chunk mentions this feature."*

On the retry loop, the Researcher reads this instruction and adjusts its approach:

- It may refine its retrieval query to find chunks that actually support (or refute) the contested claim.
- It may rephrase the draft to remove unsupported Claims.
- It may retrieve additional chunks to fill gaps identified by the Verifier.

This correction-aware re-retrieval is what gives PagePilot its ability to self-correct without human intervention.

---

## 5. Phase 4: The Closer's Pivot

### The Conversion Engine

The Closer (`graph/nodes/closer.py`) is the most sales-specific component. Its job is to transform the Researcher's factual draft into a conversion-optimised response, but only when the timing is right.

### How the Three Response Tiers Work

**Tier 1: Factual (Score < 40)**

The draft passes through unchanged. The Closer recognises that the user is still in the information-gathering phase. Being pushy at this point would damage trust and increase bounce rates.

```
User:  "How does your API authentication work?"
Draft: "We use OAuth 2.0 with JWT tokens. Here's how to configure..."
→ Closer: passes through verbatim
```

**Tier 2: Soft Pivot (Score 40–69)**

The draft is augmented with a **rotating hook** — one of four pre-written suggestions that gently invite deeper engagement without being aggressive:

```
User:  "What's included in your Pro plan?"
Draft: "The Pro plan includes..."
→ Closer appends: "💡 Most teams like yours find this capability particularly
   impactful — would you like a deeper dive?"
```

The hooks rotate per turn to avoid repetition. They're templated with placeholder variables (`{feature}`, `{metric}`) that are filled with contextual values.

**Tier 3: Hard CTA (Score ≥ 70)**

The Closer intercepts with a full **Markdown-formatted pitch** appended to the draft. This pitch includes:

- A headline: *"🎯 Ready to see it in action?"*
- A value proposition: personalised demo, live Q&A, custom pricing
- A lead-capture table prompting for email and name

```markdown
### 🎯 Ready to see it in action?

Based on everything we've discussed, I think a **personalised demo**
would answer all your remaining questions in under 15 minutes.

> **Here's what you'll get:**
> - A walkthrough tailored to *your* workflow
> - Live Q&A with a product specialist
> - A custom pricing proposal (no commitment)

| Field | Your Info |
|-------|-----------| 
| 📧 Email | *(please reply with your work email)* |
| 👤 Name  | *(optional — so we can personalise)* |
```

The chat widget's frontend also triggers a **lead capture bar** at this threshold — a compact UI panel that slides in above the input field, pre-populated with fields for name and email.

### Lead Validation

When the Closer detects an email address in the user's message (via regex extraction), it performs validation:

1. **Extraction**: `extract_email()` finds the first email-like string using a regex pattern.
2. **Business detection**: `is_business_email()` checks the domain against a hardcoded set of 20+ generic consumer email providers (Gmail, Yahoo, Outlook, Hotmail, iCloud, ProtonMail, etc.).
3. **Priority flagging**: Business emails set `lead.is_priority = True`, signalling to the admin dashboard that this lead should be followed up immediately.

---

## 6. Phase 5: The Verifier's Final Word

### The Critic Pipeline

The Verifier (`graph/nodes/verifier.py`) is an independent **quality-control layer** that prevents hallucinated, off-topic, or unprofessional responses from reaching the end-user.

### Three Independent Checks

The Verifier constructs a prompt that includes the user's question, the retrieved source chunks, and the draft response. It then asks the LLM to evaluate three criteria independently:

**Check 1: Groundedness**

> *"Is every factual claim in the draft explicitly supported by at least one source chunk?"*

This is the anti-hallucination check. If the Researcher's LLM fabricated a feature, a price point, or a competitor comparison that doesn't appear in the knowledge base, groundedness fails.

**Example failure**: Draft says "We offer 24/7 phone support" but no chunk mentions phone support. The Verifier generates: `correction_instruction: "Remove the claim about 24/7 phone support — not found in source chunks."`

**Check 2: Intent Alignment**

> *"Does the response directly and fully answer the user's original question?"*

This catches responses that are technically accurate but off-topic. A user asks about pricing; the response talks only about features. Intent alignment fails.

**Check 3: Style Check**

> *"Is the tone professional, helpful, and representative of a brand's website assistant?"*

This catches:
- Excessive emojis or slang
- Sarcastic or dismissive tone
- Hallucinated product names or company names
- Overly technical jargon when the user asked a simple question

### The Self-Correction Loop

```
          ┌─────────────────────────────────────────┐
          │                                         │
          ▼                                         │
     ┌──────────┐     ┌──────────┐    FAIL + instruction
     │ Research  │────▶│ Verifier │─────────────────┘
     └──────────┘     └──────────┘
                           │
                          PASS
                           │
                           ▼
                         [END]
```

When the Verifier rejects a draft:

1. It sets `approved: false` in the `verification` field.
2. It writes a specific `correction_instruction` into the state.
3. It sets `next_agent: "researcher"` to trigger re-routing.
4. It increments the `retry_count`.

The conditional edge `_route_after_verifier()` in `builder.py` checks:
- If `approved == false` AND `next_agent == "researcher"` → route back to Research.
- Otherwise → route to END.

### The Max Retry Safety Valve

The Verifier enforces a hard cap of **MAX_RETRIES = 2**. On the third invocation (when `retry_count >= 2`), the Verifier **force-approves** the draft regardless of quality:

```python
if retry_count >= MAX_RETRIES:
    logger.warning("MAX_RETRIES reached — force-approving draft.")
    return {
        "verification": result.model_dump(),
        "verified_response": draft,
        "next_agent": "end",
        "status": "completed",
    }
```

This prevents infinite correction loops and ensures the user always receives a response within a bounded time.

### Graceful Degradation

If the Verifier's LLM call itself fails (network error, timeout, provider outage), the Verifier **auto-approves** the draft:

```python
except Exception as exc:
    logger.error("Verifier LLM call failed: %s", exc)
    result = VerificationResult(
        approved=True,
        issues=[f"Verifier LLM error — auto-approved: {exc}"],
    )
```

This is a deliberate design choice: a flawed response is better than no response. The user's question should never go unanswered because an internal quality-check failed.

---

## 7. State Machine Walkthrough

Here's a concrete example of the state evolving through all phases:

**User message**: *"How does your pricing compare to Competitor X?"*

### State after Navigate

```python
{
    "user_message": "How does your pricing compare to Competitor X?",
    "intent": "info_request",
    "confidence": 0.85,
    "next_agent": "researcher",
    "status": "in_progress"
}
```

### State after Research

```python
{
    # ...previous fields...
    "retrieved_chunks": [
        {"content": "Our Pro plan is $99/mo...", "source_url": "https://example.com/pricing"},
        {"content": "Unlike Competitor X, we include...", "source_url": "https://example.com/compare"}
    ],
    "draft_response": "Our Pro plan is $99/mo, which includes unlimited conversations..."
}
```

### State after Closer

```python
{
    # ...previous fields...
    "closer_response": "Our Pro plan is $99/mo...\n\n🔍 *Curious how this compares for your use-case?...*",
    "session_metrics": {
        "user_intent_score": 55,    # pricing +25, competitor +30
        "cta_triggered": true,
        "cta_type": "soft_pivot",
        "turns": 1,
        "pricing_questions": 1,
        "competitor_comparisons": 1
    }
}
```

### State after Verifier (approved)

```python
{
    # ...previous fields...
    "verification": {
        "approved": true,
        "groundedness_pass": true,
        "intent_alignment_pass": true,
        "style_check_pass": true,
        "issues": [],
        "retry_count": 0
    },
    "verified_response": "Our Pro plan is $99/mo...\n\n🔍 *Curious how this compares...*",
    "status": "completed"
}
```

→ Graph routes to **END**. The `verified_response` is returned to the user.

---

## 8. Error Handling Philosophy

PagePilot follows a consistent error-handling philosophy across all components:

| Component | Failure Mode | Behaviour |
|-----------|-------------|-----------|
| **Crawler** | Page fetch fails | Log error, skip page, continue crawling |
| **Processor** | Embedding fails for one page | Log error, skip page, process remaining |
| **VectorStore** | DB connection fails | Raise exception (non-recoverable) |
| **Navigator** | LLM call fails | Default to `"researcher"` route |
| **Researcher** | LLM call fails | Return empty draft (Verifier handles) |
| **Closer** | State parsing fails | Pass-through the draft unchanged |
| **Verifier** | LLM call fails | Auto-approve the draft |
| **Verifier** | Max retries exceeded | Force-approve the draft |

The guiding principle: **the user should always receive a response.** Internal failures should degrade gracefully, not block the pipeline.

---

## 9. Data Flow Diagram

```
User Browser                Frontend (Next.js)              Backend (FastAPI)
─────────────               ──────────────────              ─────────────────
     │                            │                               │
     │  types message             │                               │
     │───────────────────────────▶│                               │
     │                            │  POST /api/chat               │
     │                            │──────────────────────────────▶│
     │                            │                               │
     │                            │                    ┌──────────┴──────────┐
     │                            │                    │    LangGraph        │
     │                            │                    │                     │
     │                            │                    │  1. Navigate        │
     │                            │                    │     ↓               │
     │                            │                    │  2. Research ◄──┐   │
     │                            │                    │     ↓          │   │
     │                            │                    │  3. Closer     │   │
     │                            │                    │     ↓          │   │
     │                            │                    │  4. Verifier ──┘   │
     │                            │                    │     ↓  (pass)      │
     │                            │                    │   [END]            │
     │                            │                    └──────────┬─────────┘
     │                            │                               │
     │                            │  { verified_response, ... }   │
     │                            │◀──────────────────────────────│
     │                            │                               │
     │  AI response (Markdown)    │                               │
     │◀───────────────────────────│                               │
     │                            │                               │
     │  (if score ≥ 70)           │                               │
     │  Lead capture bar slides in│                               │
     │                            │                               │
     │  user enters email         │                               │
     │───────────────────────────▶│                               │
     │                            │  POST /api/chat               │
     │                            │  (with lead_email attached)   │
     │                            │──────────────────────────────▶│
     │                            │                               │
```

---

## Summary

PagePilot is not a chatbot with a static prompt. It is a **dynamic, multi-agent system** where:

- The **Navigator** decides whether to inform or sell.
- The **Researcher** grounds every answer in real website content.
- The **Closer** converts interest into action at precisely the right moment.
- The **Verifier** ensures nothing hallucinates its way to the user.

This four-agent architecture, connected by LangGraph's conditional edges and powered by a self-correction loop, creates a system that is simultaneously **knowledgeable**, **persuasive**, and **trustworthy** — the three qualities every great sales representative needs.

---

*Last updated: February 2026*

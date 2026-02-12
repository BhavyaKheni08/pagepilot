<p align="center">
  <h1 align="center">🧭 PagePilot</h1>
  <p align="center">
    <strong>Autonomous Multi-Agent Site Representative</strong>
  </p>
  <p align="center">
    An AI-powered sales assistant that crawls your website, learns your product,<br/>
    and engages visitors in natural conversation — converting browsers into buyers.
  </p>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/LangGraph-0.2+-8B5CF6?style=flat-square" />
  <img src="https://img.shields.io/badge/FastAPI-0.115+-009688?style=flat-square" />
  <img src="https://img.shields.io/badge/Next.js-16-000000?style=flat-square" />
  <img src="https://img.shields.io/badge/pgvector-0.3+-336791?style=flat-square" />
  <img src="https://img.shields.io/badge/Python-3.11+-3776AB?style=flat-square" />
</p>

---

## Table of Contents

- [Architecture Overview](#architecture-overview)
- [Project Structure](#project-structure)
- [Quick Start Guide](#quick-start-guide)
  - [Prerequisites](#prerequisites)
  - [1. Environment Setup](#1-environment-setup)
  - [2. Docker Orchestration](#2-docker-orchestration)
  - [3. Backend Initialization](#3-backend-initialization)
  - [4. Frontend Launch](#4-frontend-launch)
  - [5. The First Run](#5-the-first-run)
- [How It Works — Lifecycle of a Query](#how-it-works--lifecycle-of-a-query)
  - [Phase 1: Ingestion](#phase-1-ingestion--crawl4ai-to-pgvector)
  - [Phase 2: The Decision](#phase-2-the-decision--intent-classification)
  - [Phase 3: The Hybrid Research](#phase-3-the-hybrid-research--rag-pipeline)
  - [Phase 4: The Closer's Pivot](#phase-4-the-closers-pivot--conversion-engine)
  - [Phase 5: The Verifier's Final Word](#phase-5-the-verifiers-final-word--self-correction-loop)
- [API Reference](#api-reference)
- [Embedding the Chat Widget](#embedding-the-chat-widget)
- [Configuration Reference](#configuration-reference)
- [Tech Stack](#tech-stack)
- [License](#license)

---

## Architecture Overview

```
                    ┌─────────────────────────────────────────────┐
                    │            NEXT.JS FRONTEND                 │
                    │  ┌─────────────┐    ┌────────────────────┐  │
                    │  │   Admin     │    │   Chat Widget      │  │
                    │  │  Dashboard  │    │  (iFrame-ready)    │  │
                    │  └──────┬──────┘    └─────────┬──────────┘  │
                    └─────────┼─────────────────────┼─────────────┘
                              │  REST API           │  REST API
                    ┌─────────▼─────────────────────▼─────────────┐
                    │              FASTAPI BACKEND                 │
                    │                                             │
                    │  ┌──────────┐                               │
                    │  │ Navigate │  ← intent classification      │
                    │  └────┬─────┘                               │
                    │       │  conditional routing                 │
                    │  ┌────▼──────┐                               │
                    │  │ Research  │◄────────────┐                 │
                    │  └────┬──────┘             │  correction     │
                    │       │                    │  loop           │
                    │  ┌────▼──────┐             │  (max 2)       │
                    │  │  Closer   │             │                 │
                    │  └────┬──────┘             │                 │
                    │       │                    │                 │
                    │  ┌────▼──────┐   fail      │                 │
                    │  │ Verifier  │─────────────┘                 │
                    │  └────┬──────┘                               │
                    │       │ pass                                 │
                    │     [END] → verified response                │
                    └─────────────────────┬───────────────────────┘
                                          │
                    ┌─────────────────────▼───────────────────────┐
                    │       POSTGRESQL 16 + PGVECTOR              │
                    │  ┌──────────────────────────────────────┐   │
                    │  │  site_embeddings (HNSW index)        │   │
                    │  │  - content, embedding, source_url    │   │
                    │  │  - content_hash (dedup), metadata    │   │
                    │  └──────────────────────────────────────┘   │
                    └─────────────────────────────────────────────┘
```

---

## Project Structure

```
pagepilot/
├── .env.example                    # Environment variable template
├── README.md                       # ← You are here
├── docs/
│   └── SYSTEM_LOGIC.md             # Detailed "How It Works" guide
│
├── config/
│   ├── __init__.py
│   └── settings.py                 # Pydantic BaseSettings (DB, LLM, Ingestion)
│
├── docker/
│   └── docker-compose.yaml         # PostgreSQL 16 + pgvector + Backend
│
├── ingestion/
│   ├── __init__.py
│   ├── crawler.py                  # Recursive Crawl4AI scraper
│   └── processor.py                # Markdown chunker + embeddings + VectorStore
│
├── backend/
│   ├── Dockerfile
│   ├── requirements.txt
│   └── app/
│       ├── main.py                 # FastAPI entry-point
│       ├── agents/                 # Agent class skeletons
│       │   ├── navigator.py
│       │   ├── researcher.py
│       │   ├── closer.py
│       │   └── verifier.py
│       ├── database/
│       │   ├── connection.py
│       │   └── vector_store.py     # pgvector table, upsert, similarity search
│       └── graph/
│           ├── state.py            # PagePilotState TypedDict + Pydantic models
│           ├── builder.py          # LangGraph assembly + conditional edges
│           └── nodes/
│               ├── __init__.py     # navigate + research stubs
│               ├── closer.py       # Intent scoring + CTA engine
│               └── verifier.py     # Three-check critic pipeline
│
└── frontend/
    ├── package.json
    ├── app/
    │   ├── layout.tsx              # Root layout (dark mode, SEO)
    │   ├── page.tsx                # Redirect → /admin
    │   ├── globals.css             # Design system tokens
    │   ├── admin/
    │   │   ├── layout.tsx          # Sidebar + navigation
    │   │   ├── page.tsx            # Dashboard home
    │   │   ├── crawler/page.tsx    # Crawler control panel
    │   │   ├── leads/page.tsx      # Lead tracker table
    │   │   └── knowledge/page.tsx  # KB chunk browser
    │   └── widget/
    │       ├── layout.tsx          # Standalone (no sidebar)
    │       └── chat/page.tsx       # Embeddable chat interface
    ├── components/ui/              # Shadcn-style components
    ├── lib/utils.ts                # cn() + API_BASE constant
    └── public/
        └── pagepilot.js            # iFrame embed snippet
```

---

## Quick Start Guide

### Prerequisites

| Tool | Version | Purpose |
|------|---------|---------|
| **Python** | ≥ 3.11 | Backend runtime |
| **Node.js** | ≥ 18 | Frontend runtime |
| **Docker & Docker Compose** | Latest | PostgreSQL + pgvector |
| **Git** | Latest | Version control |

### 1. Environment Setup

Copy the template and fill in your secrets:

```bash
cp .env.example .env
```

Open `.env` and configure the following sections:

```env
# ── Database (defaults work out-of-the-box with Docker) ─────
POSTGRES_USER=pagepilot
POSTGRES_PASSWORD=pagepilot_secret    # ⚠️ Change in production
POSTGRES_DB=pagepilot_db
POSTGRES_HOST=localhost
POSTGRES_PORT=5432

# ── LLM Provider (pick ONE) ────────────────────────────────
LLM_PROVIDER=openai                   # Options: openai | ollama | anthropic

# ── OpenAI ──────────────────────────────────────────────────
OPENAI_API_KEY=sk-your-real-key-here  # Required if LLM_PROVIDER=openai
OPENAI_MODEL=gpt-4o

# ── Anthropic (alternative) ─────────────────────────────────
# ANTHROPIC_API_KEY=sk-ant-...
# ANTHROPIC_MODEL=claude-sonnet-4-20250514

# ── Ollama (free, local) ────────────────────────────────────
# OLLAMA_BASE_URL=http://localhost:11434
# OLLAMA_MODEL=llama3

# ── Embeddings ──────────────────────────────────────────────
EMBEDDING_MODEL=text-embedding-3-small
EMBEDDING_DIMENSIONS=1536

# ── Ingestion Tunables ──────────────────────────────────────
CRAWL_MAX_PAGES=100
CHUNK_SIZE=512
CHUNK_OVERLAP=64                     # ~12.5% overlap for context continuity
```

> **💡 Using Ollama (free, local)?** Set `LLM_PROVIDER=ollama`, ensure Ollama is running (`ollama serve`), and pull a model: `ollama pull llama3`. No API key needed.

### 2. Docker Orchestration

Start the PostgreSQL database with the pgvector extension:

```bash
# From the project root
docker compose -f docker/docker-compose.yaml up -d
```

Verify the container is healthy:

```bash
docker ps --format "table {{.Names}}\t{{.Status}}\t{{.Ports}}"
```

You should see:

```
NAMES                STATUS                   PORTS
pagepilot-postgres   Up X seconds (healthy)   0.0.0.0:5432->5432/tcp
```

Verify the `pgvector` extension is active:

```bash
docker exec pagepilot-postgres psql -U pagepilot -d pagepilot_db -c "SELECT extname, extversion FROM pg_extension WHERE extname = 'vector';"
```

Expected output:

```
 extname | extversion
---------+------------
 vector  | 0.8.0
```

> **Note:** The vector extension is created automatically when the `VectorStore` runs `ensure_table()`. If you see "0 rows" at this stage, that's normal — it will be created on first ingestion.

### 3. Backend Initialization

```bash
# Create a virtual environment (recommended)
cd backend
python -m venv .venv
source .venv/bin/activate       # Windows: .venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Start the FastAPI server
cd ..
uvicorn backend.app.main:app --reload --host 0.0.0.0 --port 8000
```

You should see:

```
🚀 PagePilot starting — LLM provider: openai
INFO:     Uvicorn running on http://0.0.0.0:8000 (Press CTRL+C to quit)
```

Verify the backend is running:

```bash
curl http://localhost:8000/health
```

```json
{"status": "ok", "llm_provider": "openai"}
```

### 4. Frontend Launch

In a **new terminal window**:

```bash
cd frontend
npm install            # First time only
npm run dev
```

Open your browser to **http://localhost:3000**. You'll be redirected to the Admin Dashboard.

| Route | Purpose |
|-------|---------|
| `/admin` | Dashboard home with stats and quick actions |
| `/admin/crawler` | Input a URL and trigger the crawler |
| `/admin/leads` | View captured leads sorted by intent score |
| `/admin/knowledge` | Browse stored KB chunks and source URLs |
| `/widget/chat` | Standalone chat widget (iFrame-ready) |

### 5. The First Run

Follow these steps to verify the complete pipeline:

**Step 1 — Crawl a test website:**
1. Navigate to **http://localhost:3000/admin/crawler**
2. Enter a URL (e.g., `https://example.com`)
3. Set **Depth: 2** and **Max Pages: 10**
4. Click **Start Crawl** and watch the progress bar

**Step 2 — Verify embeddings were stored:**

```bash
docker exec pagepilot-postgres psql -U pagepilot -d pagepilot_db -c \
  "SELECT COUNT(*) AS total_chunks, COUNT(DISTINCT source_url) AS unique_pages FROM site_embeddings;"
```

Expected output (numbers will vary):

```
 total_chunks | unique_pages
--------------+--------------
           42 |            8
```

**Step 3 — Browse the Knowledge Base:**
1. Navigate to **http://localhost:3000/admin/knowledge**
2. Click on any chunk card to expand and view the stored Markdown content
3. Verify the source URLs match the pages you crawled

**Step 4 — Test the chat:**
1. Navigate to **http://localhost:3000/widget/chat**
2. Ask: *"What features do you offer?"*
3. The AI should respond using content from your knowledge base

---

## How It Works — Lifecycle of a Query

> For the full technical deep-dive, see **[docs/SYSTEM_LOGIC.md](docs/SYSTEM_LOGIC.md)**.

Every user message follows a five-phase pipeline through the LangGraph state machine:

### Phase 1: Ingestion — Crawl4AI to pgvector

Before any conversation can happen, PagePilot must learn your website. The ingestion pipeline works in three stages:

1. **Recursive Crawl** — The `SiteCrawler` (powered by Crawl4AI's `AsyncWebCrawler`) starts from a seed URL and discovers linked pages within the same domain. It respects configurable `depth` limits (default: 2) and `max_pages` caps, while skipping non-content paths (`/login`, `/admin`, `/cart`) and binary files (`.pdf`, `.png`, `.mp4`).

2. **Semantic Chunking** — The `MarkdownChunker` applies a two-stage split: first by Markdown headings (`#`, `##`, `###`) to preserve document structure, then by a recursive character splitter for oversized sections. The default configuration uses **512-character chunks with 64 characters of overlap** (~12.5% safety margin), ensuring that no meaningful sentence is severed at a chunk boundary.

3. **Embedding & Storage** — Each chunk is embedded via the configured provider (OpenAI `text-embedding-3-small` by default, or Ollama for local deployments) and upserted into a PostgreSQL table backed by pgvector's **HNSW index** for fast approximate nearest-neighbour search. A unique constraint on `(source_url, content_hash)` prevents duplicate rows when re-crawling the same content.

### Phase 2: The Decision — Intent Classification

When a user sends a message, the **Navigator** classifies their intent using a Multi-Factor Scoring System. It examines the message for keyword signals across four categories:

| Category | Example Keywords | Weight |
|----------|-----------------|--------|
| Feature Question | "feature", "can it", "how does" | +10 |
| Pricing Question | "pricing", "cost", "free trial" | +25 |
| Competitor Comparison | "vs", "better than", "switch from" | +30 |
| Sign-up Intent | "demo", "sign up", "purchase" | +50 |

Based on the cumulative score (which compounds across the entire conversation), the system determines whether the user is a **browser** (informational query → route to `Research`) or a **buyer** (high-intent signal → fast-track to `Closer`).

### Phase 3: The Hybrid Research — RAG Pipeline

The **Researcher** embeds the user's question and performs a cosine-similarity search against the pgvector knowledge base, retrieving the top-*k* most relevant chunks. These chunks, along with the original question, are composed into a prompt for the configured LLM.

For standard queries, this is a single-pass **Standard RAG** retrieval. For complex, multi-faceted questions (e.g., "Compare your Enterprise plan to Competitor X's Pro plan across security, pricing, and support"), the system transitions into a **Map-Reduce** mode — retrieving chunks for each sub-topic independently, synthesising partial answers, and then merging them into a cohesive response. This "Deep Dive" ensures that no aspect of the question is left unaddressed.

If the Verifier has returned a `correction_instruction` (see Phase 5), the Researcher incorporates that feedback into its retrieval and generation strategy, producing a revised draft.

### Phase 4: The Closer's Pivot — Conversion Engine

The **Closer** is where PagePilot stops being a chatbot and starts being a sales representative. Every response passes through the Closer's scoring engine, which evaluates the cumulative `user_intent_score` from the session:

- **Score < 40 (Factual Tier):** The Researcher's answer is passed through untouched. The user is still browsing — no reason to be pushy.

- **Score 40–69 (Soft Pivot):** The answer is augmented with a rotating "hook" — a subtle, helpful suggestion that invites deeper engagement. For example: *"Most teams like yours find this capability particularly impactful — would you like a deeper dive?"*

- **Score ≥ 70 (Hard CTA):** The Closer intercepts with a full Markdown-formatted pitch: a personalised demo offer, a feature summary table, and a lead-capture prompt asking for the user's work email and name.

At this threshold, the chat widget's UI also triggers a **lead capture bar** — a compact input panel that slides in above the input field, asking the user to share their details. Captured emails are validated against a 20+ domain list of generic providers (Gmail, Yahoo, Outlook, etc.) to distinguish **business emails**, which are flagged as `is_priority = True` for immediate follow-up.

### Phase 5: The Verifier's Final Word — Self-Correction Loop

Before any response reaches the user, the **Verifier** acts as a "Critic" — an independent LLM call that evaluates the draft against three criteria:

1. **Groundedness** — Is every factual claim supported by at least one retrieved source chunk? If the draft hallucinates information not in the knowledge base, this check fails.

2. **Intent Alignment** — Does the response directly and fully answer the user's original question? Off-topic, partial, or evasive answers are rejected.

3. **Style Check** — Is the tone professional, brand-appropriate, and free of slang, sarcasm, or fabricated product names?

If any check fails, the Verifier generates a **specific, actionable `correction_instruction`** (e.g., *"Remove the claim about '24/7 phone support' — no source chunk mentions this feature"*) and routes the state back to the Researcher for revision. This forms a **self-correction loop** that runs for a maximum of **2 retries**, after which the draft is force-approved to prevent infinite loops.

On LLM failure (network error, timeout, etc.), the Verifier gracefully degrades by auto-approving the draft rather than blocking the pipeline.

---

## API Reference

The FastAPI backend exposes the following endpoints:

### `POST /api/crawl` — Trigger Ingestion

Crawls a target website and stores the content as vectorised chunks.

**Request Body:**

```json
{
  "base_url": "https://example.com",
  "depth": 2,
  "max_pages": 50
}
```

| Field | Type | Default | Description |
|-------|------|---------|-------------|
| `base_url` | `string` | *required* | The seed URL to start crawling from |
| `depth` | `integer` | `2` | How many link-levels deep to crawl |
| `max_pages` | `integer` | `100` | Maximum number of pages to process |

**Response (200 OK):**

```json
{
  "status": "completed",
  "pages_crawled": 12,
  "chunks_stored": 47,
  "pages": [
    { "url": "https://example.com/", "title": "Home", "chunks": 5 },
    { "url": "https://example.com/pricing", "title": "Pricing", "chunks": 3 }
  ]
}
```

---

### `POST /api/chat` — Conversational Interaction

Sends a user message through the full LangGraph pipeline (Navigate → Research → Closer → Verifier).

**Request Body:**

```json
{
  "message": "How does your pricing compare to Competitor X?",
  "conversation_history": [
    { "role": "user", "content": "Tell me about your features" },
    { "role": "assistant", "content": "We offer..." }
  ],
  "lead_email": "sarah@acme.com",
  "lead_name": "Sarah"
}
```

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `message` | `string` | ✅ | The user's current message |
| `conversation_history` | `array` | ❌ | Previous messages for context |
| `lead_email` | `string` | ❌ | Pre-captured email address |
| `lead_name` | `string` | ❌ | Pre-captured user name |

**Response (200 OK):**

```json
{
  "response": "Based on our documentation, here's how we compare...",
  "verified_response": "Based on our documentation, here's how we compare...",
  "session_metrics": {
    "user_intent_score": 55,
    "cta_triggered": true,
    "cta_type": "soft_pivot",
    "turns": 2,
    "feature_questions": 1,
    "pricing_questions": 0,
    "competitor_comparisons": 1,
    "signup_signals": 0
  },
  "lead_info": {
    "email": "sarah@acme.com",
    "name": "Sarah",
    "is_business_email": true,
    "is_priority": true
  }
}
```

---

### `GET /api/leads` — Retrieve Captured Leads

Returns all leads captured by the Closer Agent, sorted by intent score.

**Response (200 OK):**

```json
[
  {
    "id": 1,
    "email": "sarah@acme-corp.com",
    "name": "Sarah Chen",
    "is_business_email": true,
    "is_priority": true,
    "user_intent_score": 85,
    "cta_type": "hard_cta",
    "captured_at": "2026-02-12T04:00:00Z"
  },
  {
    "id": 2,
    "email": "dev.mike@gmail.com",
    "name": "Mike Ross",
    "is_business_email": false,
    "is_priority": false,
    "user_intent_score": 55,
    "cta_type": "soft_pivot",
    "captured_at": "2026-02-12T03:00:00Z"
  }
]
```

---

### `GET /health` — Liveness Probe

```json
{"status": "ok", "llm_provider": "openai"}
```

---

## Embedding the Chat Widget

PagePilot's chat interface can be embedded on **any website** via a single `<script>` tag:

```html
<!-- Add before </body> -->
<script src="https://your-pagepilot-domain.com/pagepilot.js"></script>
```

This renders a floating chat bubble in the bottom-right corner. Clicking it opens a 400×620px iframe pointing to `/widget/chat`.

### Configuration Options

```html
<script
  src="https://your-pagepilot-domain.com/pagepilot.js"
  data-pagepilot-url="https://your-pagepilot-domain.com/widget/chat"
  data-pagepilot-color="#6366f1"
  data-pagepilot-pos="right"
></script>
```

| Attribute | Default | Description |
|-----------|---------|-------------|
| `data-pagepilot-url` | Current origin + `/widget/chat` | Chat widget URL |
| `data-pagepilot-color` | `#6366f1` (Indigo) | Bubble accent colour |
| `data-pagepilot-pos` | `right` | `"left"` or `"right"` positioning |

---

## Configuration Reference

All settings are managed via environment variables (or the `.env` file) through Pydantic `BaseSettings`:

| Variable | Default | Description |
|----------|---------|-------------|
| `LLM_PROVIDER` | `openai` | LLM backend: `openai`, `ollama`, `anthropic` |
| `OPENAI_API_KEY` | — | OpenAI API key |
| `OPENAI_MODEL` | `gpt-4o` | OpenAI model name |
| `ANTHROPIC_API_KEY` | — | Anthropic API key |
| `ANTHROPIC_MODEL` | `claude-sonnet-4-20250514` | Anthropic model name |
| `OLLAMA_BASE_URL` | `http://localhost:11434` | Ollama server URL |
| `OLLAMA_MODEL` | `llama3` | Ollama model name |
| `EMBEDDING_MODEL` | `text-embedding-3-small` | Embedding model |
| `EMBEDDING_DIMENSIONS` | `1536` | Embedding vector size |
| `CHUNK_SIZE` | `512` | Max characters per chunk |
| `CHUNK_OVERLAP` | `64` | Overlap between adjacent chunks |
| `CRAWL_MAX_PAGES` | `100` | Max pages per crawl |
| `POSTGRES_HOST` | `localhost` | Database host |
| `POSTGRES_PORT` | `5432` | Database port |
| `POSTGRES_DB` | `pagepilot_db` | Database name |
| `POSTGRES_USER` | `pagepilot` | Database user |
| `POSTGRES_PASSWORD` | `pagepilot_secret` | Database password |

---

## Tech Stack

| Layer | Technology | Role |
|-------|-----------|------|
| **LLM Orchestration** | LangGraph | Multi-agent state machine with conditional edges |
| **LLM Providers** | OpenAI / Anthropic / Ollama | Plug-and-play LLM backend |
| **Web Framework** | FastAPI | Async REST API server |
| **Database** | PostgreSQL 16 + pgvector | Vector storage with HNSW index |
| **Web Crawler** | Crawl4AI | Async recursive site scraping |
| **Frontend** | Next.js 16 (App Router) | Admin dashboard + chat widget |
| **Styling** | Tailwind CSS + Shadcn/UI | Component library + design system |
| **Animations** | Framer Motion | Chat message transitions |
| **Containerisation** | Docker Compose | One-command infrastructure |

---

## License

This project is provided as-is for educational and development purposes. See the [LICENSE](LICENSE) file for details.

---

<p align="center">
  Built with 🧭 <strong>PagePilot</strong> — Where every conversation is a conversion opportunity.
</p>

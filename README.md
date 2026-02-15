# 🧭 Sitekick

> **Autonomous Site Representative. Multimodal, Recursive, and Conversion-Driven.**

Sitekick is an advanced **multi-agent state machine** built on LangGraph. It doesn't just answer questions; it classifies intent, researches deep knowledge across domains, verifies its own answers, and dynamically pivots to lead capture when it detects buying signals.

---

## ✨ Architecture (10/10 Maturity)

Sitekick is built as a **modular multi-agent graph** that orchestrates specialized layers:

```mermaid
graph TD
    A[User Message] --> B(Navigator)
    B -->|Informational| C(Researcher)
    B -->|Transactional| D(Closer)
    C --> D
    D --> E(Verifier)
    E -->|Approved| F[End User]
    E -->|Rejected| C
```

| Layer | Agent | Role |
|-------|-------|------|
| 🧭 | **Navigator** | Intent classification & dynamic routing |
| 🔍 | **Researcher** | Hybrid Search (Vector + BM25) & LLM Synthesis |
| 🎯 | **Closer** | Intent scoring & dynamic CTA/Lead Capture |
| ✅ | **Verifier** | Three-check Quality Control (Groundedness/Style/Intent) |
| 🛰️ | **Sensor** | Recursive Multimodal Crawler (Crawl4AI + Vision) |

---

## 🚀 Quick Start

### 1. Setup Environment

**Backend (Python):**
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r backend/requirements.txt
```

**Frontend (Next.js):**
```bash
npm install
```

### 2. Configure

Create a `.env` in the root (backend uses this):
```env
# Provider (gemini, openai, ollama)
LLM_PROVIDER=ollama

# Database
POSTGRES_HOST=localhost
POSTGRES_DB=sitekick
POSTGRES_USER=postgres
POSTGRES_PASSWORD=postgres

# API Keys (if not using local Ollama)
GEMINI_API_KEY=...
```

### 3. Run Sitekick

**Terminal 1 — Agent API:**
```bash
# from project root
cd backend
python3 -m uvicorn app.main:app --reload --port 8000
```

**Terminal 2 — Sitekick UI:**
```bash
npm run dev
```

---

## 🛠️ Key Capabilities

- **Recursive Crawler:** Automatically discovers internal links up to `max_depth`.
- **Multimodal Intelligence:** Uses **Llama 3.2 Vision** to enrich the knowledge base with image context.
- **Hybrid Search:** Combines semantic vector similarity with keyword BM25 results using Reciprocal Rank Fusion (RRF).
- **Conversion Engine:** Tracks "Intent Score" across the session and surfaces Hard CTAs for high-intent users.
- **Self-Correction:** The Verifier agent provides feedback loops to the Researcher to ensure factual accuracy.

---

## 📁 Project Structure

```
sitekick/
├── backend/app/          # Modular FastAPI Backend
│   ├── agents/           # Core Agent Logic
│   ├── database/         # PGVector & Hybrid Search
│   ├── graph/            # LangGraph State Machine
│   └── ingestion/        # Parallelized Recursive Crawler
├── app/                  # Next.js App Router (Frontend)
├── components/           # UI Component Library
├── lib/api/              # API Client
└── requirements.txt      # Python dependencies
```

---

## 🛡️ Security

- All session data and vector embeddings stay local in your PostgreSQL instance.
- No third-party data tracking unless using cloud LLM providers.

---

## 📜 License

MIT

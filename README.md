# 🧭 Sitekick

> **Scrape any web page. Chat with its content. Powered by RAG.**

Sitekick is a **vector-augmented, async-first** Retrieval-Augmented Generation (RAG) system that turns any live URL into a conversational AI experience. Scrape a page, index its content, and ask questions from the **Sitekick** Next.js UI, backed by a FastAPI RAG API.

---

## ✨ Architecture

Sitekick is built as **five layered modules**, each with a single responsibility:

| Layer | Module | Role |
|-------|--------|------|
| 🛰️ **The Sensor** | `src/scraper.py` | Crawl4AI browser scraping → clean Markdown |
| 📚 **The Librarian** | `src/ingester.py` | Text splitting + ChromaDB vector indexing |
| 🔍 **The Scout** | `src/retriever.py` | Semantic similarity search over vectors |
| 🧠 **The Pilot** | `src/rag_chain.py` | LLM reasoning with retrieved context |
| 🌐 **The Cockpit** | `Sitekick/` + `api/` | Next.js UI and FastAPI RAG API |

**Supporting modules:**
- `sitekick_config.py` — Centralised configuration (reads `.env`)
- `src/_embeddings.py` — Embedding function factory (auto-selects provider)

---

## 🚀 Quick Start

### 1. Clone & Setup

**Backend (Python):**
```bash
cd sitekick
python3 -m venv .venv
source .venv/bin/activate   # or .venv\Scripts\activate on Windows
pip install -r requirements.txt
```

**Frontend (Sitekick):**
```bash
cd Sitekick
npm install
```

### 2. Configure

**Backend** — at project root:
```bash
cp .env.example .env
# Edit .env with your API keys (GEMINI_API_KEY, OPENAI_API_KEY, etc.)
```

**Frontend** — in `Sitekick/`:
```bash
cp .env.example .env.local
# Set NEXT_PUBLIC_SITEKICK_API=http://localhost:8000
```

**LLM Provider Auto-Detection:**
- Set `GEMINI_API_KEY` → uses Google Gemini (recommended, free tier)
- Set `OPENAI_API_KEY` → uses OpenAI
- Neither set → falls back to **Ollama** (local, no API key needed)

### 3. Run

**Terminal 1 — RAG API:**
```bash
# from project root
uvicorn api.main:app --reload --port 8000
```

**Terminal 2 — Sitekick UI:**
```bash
cd Sitekick && npm run dev
```

Open **http://localhost:3000**. Create a Sitekick (enter a URL), wait for scrape & ingest, then chat from the dashboard.

### 4. Use

1. On the homepage, enter a URL and click **INITIALIZE** to scrape and index the page.
2. Open the dashboard for that Sitekick and use the **Sitekick** chat card to ask questions about the page.
3. View **My Sitekicks** and **Knowledge Base** for indexed sources and stats.

---

## 📁 Project Structure

```
sitekick/
├── api/                  # RAG API (FastAPI) — sources, chat, provider, collection
│   ├── main.py
│   └── routers/
├── src/                  # Core RAG pipeline
│   ├── scraper.py        # Layer 1 — Web scraping
│   ├── ingester.py       # Layer 2 — Chunking & ChromaDB
│   ├── retriever.py      # Layer 3 — Vector search
│   ├── rag_chain.py      # Layer 4 — LLM reasoning
│   └── _embeddings.py
├── Sitekick/             # Next.js frontend (primary UI)
│   ├── app/              # App Router pages
│   └── lib/api/          # Sitekick API client
├── sitekick_config.py   # Global configuration
├── requirements.txt      # Python dependencies
├── data/                 # Scraped Markdown (auto-created)
└── vector_db/            # ChromaDB storage (auto-created)
```

---

## ⚠️ Streamlit (deprecated)

The previous Streamlit UI (`app.py` and `src/app.py`) is **deprecated**. Use the Sitekick + RAG API flow above. To run the old UI anyway:

```bash
streamlit run app.py
# or for Phase 3 (URL + PDF): streamlit run src/app.py
```

---

## 🔧 Configuration

All settings live in `.env`. Key options:

| Variable | Default | Description |
|----------|---------|-------------|
| `GEMINI_API_KEY` | — | Google Gemini API key |
| `OPENAI_API_KEY` | — | OpenAI API key |
| `OLLAMA_MODEL` | `llama3` | Local Ollama model |
| `EMBEDDING_MODEL` | `nomic-embed-text` | Embedding model name |
| `CHUNK_SIZE` | `512` | Text chunk size (chars) |
| `CHUNK_OVERLAP` | `64` | Overlap between chunks |

---

## 🛡️ Security

- API keys are **never** committed (`.env` is gitignored)
- All data stays local (`data/` and `vector_db/` are gitignored)
- ChromaDB runs in persistent mode — no external database needed

---

## 📜 License

MIT

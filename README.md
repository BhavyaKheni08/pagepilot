# 🧭 PagePilot

> **Scrape any web page. Chat with its content. Powered by RAG.**

PagePilot is a **vector-augmented, async-first** Retrieval-Augmented Generation (RAG) system that turns any live URL into a conversational AI experience. Scrape a page, index its content, and ask questions — all from a beautiful Streamlit interface.

---

## ✨ Architecture

PagePilot is built as **five layered modules**, each with a single responsibility:

| Layer | Module | Role |
|-------|--------|------|
| 🛰️ **The Sensor** | `scraper.py` | Crawl4AI browser scraping → clean Markdown |
| 📚 **The Librarian** | `ingester.py` | Text splitting + ChromaDB vector indexing |
| 🔍 **The Scout** | `retriever.py` | Semantic similarity search over vectors |
| 🧠 **The Pilot** | `rag_chain.py` | LLM reasoning with retrieved context |
| 🎛️ **The Cockpit** | `app.py` | Streamlit UI tying everything together |

**Supporting modules:**
- `config.py` — Centralised configuration (reads `.env`)
- `_embeddings.py` — Embedding function factory (auto-selects provider)

---

## 🚀 Quick Start

### 1. Clone & Setup

```bash
cd pagepilot
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 2. Configure

```bash
cp .env.example .env
# Edit .env with your API keys
```

**LLM Provider Auto-Detection:**
- Set `GEMINI_API_KEY` → uses Google Gemini (recommended, free tier)
- Set `OPENAI_API_KEY` → uses OpenAI
- Neither set → falls back to **Ollama** (local, no API key needed)

### 3. Run

```bash
streamlit run app.py
```

### 4. Use

1. Paste a URL in the sidebar
2. Click **🚀 Scrape**
3. Start chatting about the page content!

---

## 📁 Project Structure

```
pagepilot/
├── app.py              # Layer 5 — Streamlit UI
├── scraper.py          # Layer 1 — Web scraping
├── ingester.py         # Layer 2 — Text chunking & indexing
├── retriever.py        # Layer 3 — Vector search
├── rag_chain.py        # Layer 4 — LLM reasoning
├── config.py           # Global configuration
├── _embeddings.py      # Embedding function factory
├── requirements.txt    # Python dependencies
├── .env.example        # Environment template
├── .streamlit/
│   └── config.toml     # Streamlit theme
├── data/               # Scraped Markdown files (auto-created)
└── vector_db/          # ChromaDB persistent storage (auto-created)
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

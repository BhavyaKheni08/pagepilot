"""
Layer 5 — The Cockpit  (src/app.py)
────────────────────────────────────
The Streamlit interface — Phase 3: Visual + Hybrid PDF.

Now supports two modes:
1. URL Scraper (Text + Image Transcription)
2. PDF Uploader (Hybrid 3-Stream Processing)

Run:
    streamlit run src/app.py
"""

import asyncio
import sys
import os
import shutil
import threading
from pathlib import Path

# Ensure project root is importable
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import streamlit as st
from pagepilot_config import TEMP_DIR


def _run_async(coro):
    """Run an async coroutine from Streamlit (which uses uvloop)."""
    result = [None]
    exception = [None]

    def _thread_target():
        try:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            result[0] = loop.run_until_complete(coro)
            loop.close()
        except Exception as e:
            exception[0] = e

    t = threading.Thread(target=_thread_target)
    t.start()
    t.join()
    if exception[0]:
        raise exception[0]
    return result[0]

# ── Page Config ─────────────────────────────────────────────
st.set_page_config(
    page_title="PagePilot",
    page_icon="🧭",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Custom CSS ──────────────────────────────────────────────
st.markdown("""
<style>
    /* ── Global ─────────────────────────────────────────── */
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');

    .stApp { font-family: 'Inter', sans-serif; }

    /* ── Hero Header ───────────────────────────────────── */
    .hero {
        background: linear-gradient(135deg, #0f0c29 0%, #302b63 50%, #24243e 100%);
        padding: 2rem 2.5rem;
        border-radius: 16px;
        margin-bottom: 1.5rem;
        border: 1px solid rgba(255,255,255,0.08);
        box-shadow: 0 8px 32px rgba(0,0,0,0.3);
    }
    .hero h1 {
        background: linear-gradient(90deg, #00d2ff, #7b2ff7, #ff6b6b);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        font-size: 2.4rem;
        font-weight: 700;
        margin: 0;
        letter-spacing: -0.5px;
    }
    .hero p {
        color: rgba(255,255,255,0.6);
        font-size: 1rem;
        margin: 0.5rem 0 0 0;
    }
    .hero .version-tag {
        display: inline-block;
        background: rgba(123, 47, 247, 0.2);
        color: #b388ff;
        padding: 2px 10px;
        border-radius: 50px;
        font-size: 0.7rem;
        font-weight: 500;
        margin-left: 8px;
        vertical-align: middle;
    }

    /* ── Badge Styles ──────────────────────────────────── */
    .status-badge {
        display: inline-flex;
        align-items: center;
        gap: 6px;
        padding: 6px 14px;
        border-radius: 50px;
        font-size: 0.78rem;
        font-weight: 500;
        letter-spacing: 0.3px;
    }
    .status-ready {
        background: rgba(0, 210, 106, 0.12);
        color: #00d26a;
        border: 1px solid rgba(0, 210, 106, 0.2);
    }
    .status-waiting {
        background: rgba(255, 171, 0, 0.12);
        color: #ffab00;
        border: 1px solid rgba(255, 171, 0, 0.2);
    }
    .phase-badge {
        display: inline-block;
        background: rgba(255, 107, 107, 0.12);
        color: #ff6b6b;
        padding: 3px 10px;
        border-radius: 50px;
        font-size: 0.65rem;
        font-weight: 600;
        letter-spacing: 0.5px;
        border: 1px solid rgba(255, 107, 107, 0.25);
    }

    /* ── Metrics ───────────────────────────────────────── */
    .metric-card {
        background: linear-gradient(145deg, rgba(255,255,255,0.05), rgba(255,255,255,0.02));
        border: 1px solid rgba(255,255,255,0.08);
        border-radius: 12px;
        padding: 1rem 0.8rem;
        text-align: center;
        transition: transform 0.2s ease, box-shadow 0.2s ease;
    }
    .metric-card:hover {
        transform: translateY(-2px);
        box-shadow: 0 4px 20px rgba(0,0,0,0.2);
    }
    .metric-value {
        font-size: 1.6rem;
        font-weight: 700;
        background: linear-gradient(90deg, #00d2ff, #7b2ff7);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
    }
    .metric-value.visual {
        background: linear-gradient(90deg, #ff6b6b, #ffc107);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
    }
    .metric-label {
        color: rgba(255,255,255,0.5);
        font-size: 0.7rem;
        text-transform: uppercase;
        letter-spacing: 1px;
        margin-top: 4px;
    }

    /* ── Chat bubbles ──────────────────────────────────── */
    .chat-user {
        background: linear-gradient(135deg, #302b63, #24243e);
        border: 1px solid rgba(123, 47, 247, 0.2);
        border-radius: 16px 16px 4px 16px;
        padding: 1rem 1.2rem;
        margin: 0.5rem 0;
    }
    .chat-assistant {
        background: linear-gradient(135deg, rgba(0,210,255,0.06), rgba(123,47,247,0.06));
        border: 1px solid rgba(0,210,255,0.15);
        border-radius: 16px 16px 16px 4px;
        padding: 1rem 1.2rem;
        margin: 0.5rem 0;
    }

    /* ── UI Elements ───────────────────────────────────── */
    .source-chip {
        display: inline-block;
        background: rgba(123, 47, 247, 0.15);
        color: #b388ff;
        padding: 4px 12px;
        border-radius: 50px;
        font-size: 0.75rem;
        border: 1px solid rgba(123, 47, 247, 0.25);
        max-width: 100%;
        overflow: hidden;
        text-overflow: ellipsis;
        white-space: nowrap;
    }
    .vision-indicator {
        display: inline-flex;
        align-items: center;
        gap: 5px;
        background: rgba(255, 193, 7, 0.1);
        color: #ffc107;
        padding: 4px 12px;
        border-radius: 50px;
        font-size: 0.72rem;
        font-weight: 500;
        border: 1px solid rgba(255, 193, 7, 0.2);
        margin-top: 6px;
    }
    .stTextInput input {
        background: rgba(255,255,255,0.05) !important;
        border: 1px solid rgba(255,255,255,0.12) !important;
        border-radius: 10px !important;
    }
    .stButton > button {
        background: linear-gradient(135deg, #7b2ff7, #00d2ff) !important;
        color: white !important;
        border-radius: 10px !important;
        font-weight: 600 !important;
    }

    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
    header {visibility: hidden;}
</style>
""", unsafe_allow_html=True)


# ── Session State Initialization ────────────────────────────
if "messages" not in st.session_state:
    st.session_state.messages = []
if "source_name" not in st.session_state:
    st.session_state.source_name = None
if "is_ready" not in st.session_state:
    st.session_state.is_ready = False
if "chunk_count" not in st.session_state:
    st.session_state.chunk_count = 0
if "visual_chunks" not in st.session_state:
    st.session_state.visual_chunks = 0
if "pdf_chunks" not in st.session_state:
    st.session_state.pdf_chunks = 0
if "mode" not in st.session_state:
    st.session_state.mode = "url"  # url or pdf


# ─────────────────────────────────────────────────────────────
# SIDEBAR
# ─────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("### 🧭 PagePilot")
    st.caption("Visual Knowledge Engine")
    st.markdown('<span class="phase-badge">PHASE 3 · HYBRID PDF</span>', unsafe_allow_html=True)

    st.divider()

    # ── Mode Switcher ───────────────────────────────────────
    mode = st.radio("Input Source", ["Web URL", "PDF Document"], index=0 if st.session_state.mode == "url" else 1)
    st.session_state.mode = "url" if mode == "Web URL" else "pdf"

    if st.session_state.mode == "url":
        # ── URL Mode ────────────────────────────────────────
        url_input = st.text_input(
            "Enter URL",
            placeholder="https://example.com/pricing",
            label_visibility="collapsed",
        )
        col1, col2 = st.columns(2)
        with col1:
            scrape_btn = st.button("🚀 Scrape", use_container_width=True)
        with col2:
            force_btn = st.button("🔄 Re-scrape", use_container_width=True)

        if scrape_btn or force_btn:
            if not url_input:
                st.error("Enter a URL first.")
            else:
                force = force_btn
                with st.status("🛰️ Scraping page...", expanded=True) as status:
                    try:
                        # 1. Scrape
                        st.write("📡 Launching browser...")
                        from src.scraper import scrape_url
                        scrape_result = _run_async(scrape_url(url_input, force=force))
                        st.write(f"✅ Text extracted ({scrape_result.word_count} words)")

                        # 2. Ingest
                        st.write("📚 Chunking text...")
                        from src.ingester import ingest_document, ingest_visual_data
                        stats = ingest_document(scrape_result.md_path, url_input, force=force)

                        # 3. Vision
                        visual_chunks = 0
                        if scrape_result.images and not scrape_result.cached:
                            from pagepilot_config import VISION_ENABLED
                            if VISION_ENABLED:
                                st.write("👁️ Analyzing images...")
                                from src.vision import extract_and_transcribe
                                transcriptions = extract_and_transcribe(scrape_result.images, url_input)
                                v_stats = ingest_visual_data(transcriptions, url_input, force=force)
                                visual_chunks = v_stats["visual_chunks"]
                                st.write(f"✅ Indexed {visual_chunks} visual chunks")

                        st.session_state.source_name = url_input
                        st.session_state.is_ready = True
                        st.session_state.chunk_count = stats["chunks"]
                        st.session_state.visual_chunks = visual_chunks
                        st.session_state.pdf_chunks = 0
                        st.session_state.messages = []
                        status.update(label="✅ Ready!", state="complete")

                    except Exception as e:
                        status.update(label="❌ Failed", state="error")
                        st.error(str(e))

    else:
        # ── PDF Mode ────────────────────────────────────────
        uploaded_file = st.file_uploader(
            "Upload PDF", type=["pdf"], label_visibility="collapsed"
        )
        process_btn = st.button("⚡ Process PDF", use_container_width=True)

        if process_btn and uploaded_file:
            with st.status("⚡ Processing PDF...", expanded=True) as status:
                try:
                    # Save upload
                    temp_path = TEMP_DIR / uploaded_file.name
                    with open(temp_path, "wb") as f:
                        f.write(uploaded_file.getbuffer())

                    # 1. Hybrid Processing
                    st.write("🧠 Running 3-Stream Hybrid Engine...")
                    
                    # Create a progress callback
                    progress_bar = st.progress(0)
                    status_text = st.empty()
                    
                    def update_progress(step, current, total):
                        pct = current / total if total else 0
                        progress_bar.progress(pct)
                        status_text.text(f"{step}: Page {current}/{total}")

                    from src.pdf_processor import process_pdf
                    result = process_pdf(
                        temp_path,
                        enable_page_vision=True,
                        enable_surgical_vision=True,
                        progress_callback=update_progress
                    )
                    
                    st.write(f"✅ Visual Summary: {result.pages_with_visuals}/{result.total_pages} pages")
                    st.write(f"✅ Extracted Images: {result.total_images} objects")

                    # 2. Ingest
                    st.write("📚 Building Knowledge Bricks...")
                    from src.ingester import ingest_pdf_document
                    stats = ingest_pdf_document(result, force=True)
                    
                    st.session_state.source_name = result.filename
                    st.session_state.is_ready = True
                    st.session_state.chunk_count = 0  # pure text chunks
                    st.session_state.visual_chunks = 0
                    st.session_state.pdf_chunks = stats["chunks"]
                    st.session_state.messages = []
                    
                    status.update(label="✅ PDF Ready!", state="complete")

                except Exception as e:
                    status.update(label="❌ Failed", state="error")
                    st.error(f"Error: {e}")

    st.divider()

    # ── Status Panel ────────────────────────────────────────
    if st.session_state.is_ready:
        st.markdown('<span class="status-badge status-ready">● Ready</span>', unsafe_allow_html=True)
        st.markdown(f'<span class="source-chip">📄 {st.session_state.source_name}</span>', unsafe_allow_html=True)
        
        # Metrics
        c1, c2 = st.columns(2)
        with c1:
            val = st.session_state.chunk_count + st.session_state.pdf_chunks
            st.markdown(f"""<div class="metric-card"><div class="metric-value">{val}</div><div class="metric-label">Chunks</div></div>""", unsafe_allow_html=True)
        with c2:
            val = st.session_state.visual_chunks + (1 if st.session_state.pdf_chunks > 0 else 0)
            st.markdown(f"""<div class="metric-card"><div class="metric-value visual">{val}</div><div class="metric-label">Visual</div></div>""", unsafe_allow_html=True)

    # ── Reset ───────────────────────────────────────────────
    if st.button("🗑️ Clear All", use_container_width=True):
        from src.ingester import clear_collection
        clear_collection()
        st.session_state.is_ready = False
        st.session_state.messages = []
        st.rerun()


# ─────────────────────────────────────────────────────────────
# MAIN CHAT
# ─────────────────────────────────────────────────────────────

st.markdown("""
<div class="hero">
    <h1>🧭 PagePilot <span class="version-tag">Phase 3 · Hybrid</span></h1>
    <p>Multimodal Intelligence: Web Pages + Hybrid PDFs</p>
</div>
""", unsafe_allow_html=True)

if not st.session_state.is_ready:
    st.markdown("""
    <div style="text-align: center; padding: 4rem; opacity: 0.6;">
        <h2>Waiting for content...</h2>
        <p>Enter a URL or upload a PDF in the sidebar to begin.</p>
    </div>
    """, unsafe_allow_html=True)

else:
    # Chat History
    for msg in st.session_state.messages:
        avatar = "🧑‍✈️" if msg["role"] == "user" else "🧭"
        with st.chat_message(msg["role"], avatar=avatar):
            st.markdown(msg["content"])

    # Input
    if prompt := st.chat_input("Ask about the document..."):
        st.session_state.messages.append({"role": "user", "content": prompt})
        with st.chat_message("user", avatar="🧑‍✈️"):
            st.markdown(prompt)

        with st.chat_message("assistant", avatar="🧭"):
            with st.spinner("Analyzing..."):
                try:
                    from src.rag_chain import ask
                    answer = ask(
                        prompt, 
                        source_url=st.session_state.source_name,
                        chat_history=st.session_state.messages[:-1]
                    )
                    st.markdown(answer)
                    st.session_state.messages.append({"role": "assistant", "content": answer})
                except Exception as e:
                    st.error(f"Error: {e}")

"""
Layer 5 — The Cockpit  (app.py)
────────────────────────────────
The Streamlit interface that brings all layers together.

Run:
    streamlit run app.py
"""

import asyncio
import threading
import time
from pathlib import Path

import streamlit as st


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

# ── Page Config (must be first Streamlit call) ──────────────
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

    .stApp {
        font-family: 'Inter', sans-serif;
    }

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

    /* ── Status Badge ──────────────────────────────────── */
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

    /* ── Metric Cards ──────────────────────────────────── */
    .metric-card {
        background: linear-gradient(145deg, rgba(255,255,255,0.05), rgba(255,255,255,0.02));
        border: 1px solid rgba(255,255,255,0.08);
        border-radius: 12px;
        padding: 1.2rem;
        text-align: center;
        transition: transform 0.2s ease, box-shadow 0.2s ease;
    }
    .metric-card:hover {
        transform: translateY(-2px);
        box-shadow: 0 4px 20px rgba(0,0,0,0.2);
    }
    .metric-value {
        font-size: 1.8rem;
        font-weight: 700;
        background: linear-gradient(90deg, #00d2ff, #7b2ff7);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
    }
    .metric-label {
        color: rgba(255,255,255,0.5);
        font-size: 0.8rem;
        text-transform: uppercase;
        letter-spacing: 1px;
        margin-top: 4px;
    }

    /* ── Chat Messages ─────────────────────────────────── */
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

    /* ── Source Chip ────────────────────────────────────── */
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

    /* ── Sidebar Tweaks ────────────────────────────────── */
    section[data-testid="stSidebar"] {
        background: linear-gradient(180deg, #0f0c29 0%, #1a1545 100%);
        border-right: 1px solid rgba(255,255,255,0.06);
    }

    /* ── Buttons ───────────────────────────────────────── */
    .stButton > button {
        background: linear-gradient(135deg, #7b2ff7, #00d2ff) !important;
        color: white !important;
        border: none !important;
        border-radius: 10px !important;
        font-weight: 600 !important;
        padding: 0.6rem 1.5rem !important;
        transition: all 0.3s ease !important;
        box-shadow: 0 4px 15px rgba(123, 47, 247, 0.3) !important;
    }
    .stButton > button:hover {
        transform: translateY(-1px) !important;
        box-shadow: 0 6px 25px rgba(123, 47, 247, 0.5) !important;
    }

    /* ── Input Fields ──────────────────────────────────── */
    .stTextInput input {
        background: rgba(255,255,255,0.05) !important;
        border: 1px solid rgba(255,255,255,0.12) !important;
        border-radius: 10px !important;
        color: white !important;
        padding: 0.7rem 1rem !important;
    }
    .stTextInput input:focus {
        border-color: rgba(123, 47, 247, 0.5) !important;
        box-shadow: 0 0 0 2px rgba(123, 47, 247, 0.15) !important;
    }

    /* ── Hide Streamlit defaults ───────────────────────── */
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
    header {visibility: hidden;}
</style>
""", unsafe_allow_html=True)


# ── Session State Initialization ────────────────────────────
if "messages" not in st.session_state:
    st.session_state.messages = []
if "scraped_url" not in st.session_state:
    st.session_state.scraped_url = None
if "is_ready" not in st.session_state:
    st.session_state.is_ready = False
if "chunk_count" not in st.session_state:
    st.session_state.chunk_count = 0


# ─────────────────────────────────────────────────────────────
# SIDEBAR
# ─────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("### 🧭 PagePilot")
    st.caption("Talk to any web page")

    st.divider()

    # ── URL Input ───────────────────────────────────────────
    st.markdown("##### 🔗 Target URL")
    url_input = st.text_input(
        "Enter a URL to scrape",
        placeholder="https://example.com/pricing",
        label_visibility="collapsed",
        key="url_input",
    )

    col1, col2 = st.columns(2)
    with col1:
        scrape_btn = st.button("🚀 Scrape", use_container_width=True, key="scrape_btn")
    with col2:
        force_btn = st.button("🔄 Re-scrape", use_container_width=True, key="force_btn")

    # ── Scrape Logic ────────────────────────────────────────
    if scrape_btn or force_btn:
        if not url_input:
            st.error("Please enter a URL first.")
        else:
            force = force_btn
            with st.status("🛰️ Scraping page...", expanded=True) as status:
                try:
                    # Layer 1: Scrape
                    st.write("📡 Launching browser...")
                    from scraper import scrape_url
                    md_path = _run_async(scrape_url(url_input, force=force))
                    st.write(f"✅ Scraped → `{md_path.name}`")

                    # Layer 2: Ingest
                    st.write("📚 Chunking & embedding...")
                    from ingester import ingest_document
                    stats = ingest_document(md_path, url_input, force=force)
                    st.write(f"✅ Indexed **{stats['chunks']}** chunks")

                    # Update state
                    st.session_state.scraped_url = url_input
                    st.session_state.is_ready = True
                    st.session_state.chunk_count = stats["chunks"]
                    st.session_state.messages = []  # Fresh chat for new URL

                    status.update(label="✅ Ready to chat!", state="complete")

                except Exception as e:
                    status.update(label="❌ Scrape failed", state="error")
                    st.error(f"Error: {e}")

    st.divider()

    # ── Status Panel ────────────────────────────────────────
    st.markdown("##### 📊 Status")

    if st.session_state.is_ready:
        st.markdown(
            '<span class="status-badge status-ready">● Ready</span>',
            unsafe_allow_html=True,
        )
        st.markdown(
            f'<span class="source-chip">🔗 {st.session_state.scraped_url}</span>',
            unsafe_allow_html=True,
        )

        col_a, col_b = st.columns(2)
        with col_a:
            st.markdown(f"""
            <div class="metric-card">
                <div class="metric-value">{st.session_state.chunk_count}</div>
                <div class="metric-label">Chunks</div>
            </div>
            """, unsafe_allow_html=True)
        with col_b:
            st.markdown(f"""
            <div class="metric-card">
                <div class="metric-value">{len(st.session_state.messages) // 2}</div>
                <div class="metric-label">Turns</div>
            </div>
            """, unsafe_allow_html=True)
    else:
        st.markdown(
            '<span class="status-badge status-waiting">○ Waiting for URL</span>',
            unsafe_allow_html=True,
        )

    st.divider()

    # ── LLM Provider Info ───────────────────────────────────
    st.markdown("##### 🤖 AI Engine")
    try:
        from rag_chain import get_provider_info
        info = get_provider_info()
        st.info(f"**{info['display']}**")
    except Exception:
        st.warning("Provider not configured")

    # ── Clear Chat ──────────────────────────────────────────
    if st.button("🗑️ Clear Chat", use_container_width=True):
        st.session_state.messages = []
        st.rerun()

    # ── Clear Vector DB ─────────────────────────────────────
    if st.button("🧹 Reset Vector DB", use_container_width=True):
        from ingester import clear_collection
        clear_collection()
        st.session_state.is_ready = False
        st.session_state.scraped_url = None
        st.session_state.chunk_count = 0
        st.session_state.messages = []
        st.success("Vector DB cleared!")
        st.rerun()


# ─────────────────────────────────────────────────────────────
# MAIN AREA
# ─────────────────────────────────────────────────────────────

# ── Hero Header ─────────────────────────────────────────────
st.markdown("""
<div class="hero">
    <h1>🧭 PagePilot</h1>
    <p>Scrape any web page and have an AI-powered conversation about its content.</p>
</div>
""", unsafe_allow_html=True)


# ── Chat Interface ──────────────────────────────────────────
if not st.session_state.is_ready:
    # Empty state
    st.markdown("---")
    col_l, col_c, col_r = st.columns([1, 2, 1])
    with col_c:
        st.markdown(
            """
            <div style="text-align: center; padding: 3rem 1rem;">
                <div style="font-size: 4rem; margin-bottom: 1rem;">🌐</div>
                <h3 style="color: rgba(255,255,255,0.7); font-weight: 500;">
                    Enter a URL to get started
                </h3>
                <p style="color: rgba(255,255,255,0.4); font-size: 0.9rem;">
                    Paste a URL in the sidebar, hit <strong>Scrape</strong>, and start chatting!
                </p>
            </div>
            """,
            unsafe_allow_html=True,
        )
else:
    # Display chat history
    for msg in st.session_state.messages:
        css_class = "chat-user" if msg["role"] == "user" else "chat-assistant"
        icon = "🧑‍✈️" if msg["role"] == "user" else "🧭"
        with st.chat_message(msg["role"], avatar=icon):
            st.markdown(msg["content"])

    # Chat input
    if prompt := st.chat_input("Ask anything about the page..."):
        # Display user message
        st.session_state.messages.append({"role": "user", "content": prompt})
        with st.chat_message("user", avatar="🧑‍✈️"):
            st.markdown(prompt)

        # Generate response
        with st.chat_message("assistant", avatar="🧭"):
            with st.spinner("Thinking..."):
                try:
                    from rag_chain import ask

                    answer = ask(
                        prompt,
                        source_url=st.session_state.scraped_url,
                        chat_history=st.session_state.messages[:-1],  # Exclude current
                    )
                    st.markdown(answer)
                    st.session_state.messages.append(
                        {"role": "assistant", "content": answer}
                    )
                except Exception as e:
                    error_msg = f"⚠️ Error: {e}"
                    st.error(error_msg)
                    st.session_state.messages.append(
                        {"role": "assistant", "content": error_msg}
                    )

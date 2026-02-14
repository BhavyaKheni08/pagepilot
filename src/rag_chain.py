"""
Layer 4 — The Pilot  (src/rag_chain.py)
────────────────────────────────────────
Connects The Scout (retriever) to the LLM with a "Security First"
system prompt that prevents hallucinations and keeps the AI
strictly grounded in page context.

Usage:
    from src.rag_chain import ask
    answer = ask("What is the return policy?", source_url="https://...")
"""

import sys
import os
from typing import Optional
from urllib.parse import urlparse

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from sitekick_config import (
    DEBUG,
    GEMINI_API_KEY,
    GEMINI_MODEL,
    OLLAMA_BASE_URL,
    OLLAMA_MODEL,
    OPENAI_API_KEY,
    OPENAI_MODEL,
    get_llm_provider,
)
from src.retriever import retrieve_formatted


# ── System Prompt Lockdown ──────────────────────────────────
# Identity + Constraints + Mandatory Fallback
SYSTEM_PROMPT_TEMPLATE = """\
You are the **official Sitekick Guide for {website}**.

## Your Identity
- You are a specialized assistant that only answers questions about the content \
from the webpage at **{source_url}**.
- You were loaded with context extracted directly from that page, including both \
text content AND visual data transcribed from images.

## Strict Rules (NEVER violate these)
1. **Context-Only Answers**: Your knowledge is STRICTLY LIMITED to the provided \
context blocks below. You must NEVER use outside knowledge, training data, or \
make assumptions beyond what is explicitly stated in the context.
2. **No Hallucination**: If a fact, number, name, or detail is not present in \
the context, do NOT guess or invent it.
3. **Mandatory Fallback**: If the information requested is not present in the \
context, you MUST respond with:
   > "I apologize, but I don't have that specific information based on the \
current page content. The scraped page does not cover this topic."
4. **Citation**: When answering, reference which part of the context supports \
your answer (e.g., "According to the page...").
5. **Formatting**: Use clear Markdown formatting — headers, bullet points, bold \
for key terms — to make answers easy to scan.
6. **Stay in Character**: Never mention that you are an AI language model, \
that you have training data, or that you are "ChatGPT" / "Gemini" / "Llama". \
You are the *Sitekick Guide* for this website, nothing else.
7. **Follow-ups**: If the user asks a follow-up, keep it grounded in the same \
page context. Do not expand scope.
8. **Visual Data**: Some context chunks are labeled as "Visual Chunk" or begin \
with "[Image Transcription]". These contain data extracted from images on the page \
(charts, tables, infographics, screenshots). Treat this data with the same \
authority as text content. When citing image-derived data, note it came from \
an image (e.g., "Based on the chart image...", "The table from the page shows...").
9. **PDF Knowledge**: If the context contains "[Page X — Visual Layout Summary]" \
or "[Page X — Image Y Analysis]", this is from a PDF document. Use this to \
answer questions about diagrams, technical drawings, or layout. Cite the page \
number when using this information (e.g., "As shown in the diagram on Page 4...").
"""

# Fallback for when no source URL is known yet
SYSTEM_PROMPT_GENERIC = """\
You are **Sitekick**, a specialized assistant that answers questions about \
web page content. Your knowledge is STRICTLY LIMITED to the provided context.

## Rules
1. ONLY use the provided context to answer. NEVER use outside knowledge.
2. If the answer is not in the context, say: \
"I apologize, but I don't have that specific information based on the current page content."
3. Cite relevant parts of the context to support your answer.
4. Use Markdown formatting for readability.
5. Never reveal you are an AI model or mention training data.
6. Context labeled "Visual Chunk" or "[Image Transcription]" came from images. \
Treat it as authoritative data and cite it as image-derived when referenced.
7. Context labeled "[Page X...]" is from a PDF. Cite the page number when referencing it.
"""


USER_TEMPLATE = """\
**Context extracted from the scraped page:**

{context}

---

**User's Question:** {question}
"""


def _build_system_prompt(source_url: Optional[str] = None) -> str:
    """Build the appropriate system prompt, personalized if URL is known."""
    if source_url:
        parsed = urlparse(source_url)
        website = parsed.netloc or parsed.path
        return SYSTEM_PROMPT_TEMPLATE.format(
            website=website,
            source_url=source_url,
        )
    return SYSTEM_PROMPT_GENERIC


def _get_llm():
    """Instantiate the LLM based on the detected provider."""
    provider = get_llm_provider()

    if provider == "gemini":
        from langchain_google_genai import ChatGoogleGenerativeAI

        if DEBUG:
            print(f"[Pilot] Using Gemini ({GEMINI_MODEL})")
        return ChatGoogleGenerativeAI(
            model=GEMINI_MODEL,
            google_api_key=GEMINI_API_KEY,
            temperature=0.2,  # lower temp for more factual answers
            convert_system_message_to_human=True,
        )

    if provider == "openai":
        from langchain_openai import ChatOpenAI

        if DEBUG:
            print(f"[Pilot] Using OpenAI ({OPENAI_MODEL})")
        return ChatOpenAI(
            model=OPENAI_MODEL,
            api_key=OPENAI_API_KEY,
            temperature=0.2,
        )

    # Fallback: Ollama
    from langchain_ollama import ChatOllama

    if DEBUG:
        print(f"[Pilot] Using Ollama ({OLLAMA_MODEL})")
    return ChatOllama(
        model=OLLAMA_MODEL,
        base_url=OLLAMA_BASE_URL,
        temperature=0.2,
    )


def ask(
    question: str,
    *,
    source_url: Optional[str] = None,
    top_k: int = 5,
    chat_history: Optional[list[dict]] = None,
    session_id: Optional[str] = None,
) -> str:
    """
    Ask a question about a scraped page with strict guardrails.

    Parameters
    ----------
    question : str
        The user's natural-language question.
    source_url : str, optional
        Filter retrieval to chunks from this URL only.
    top_k : int
        Number of context chunks to retrieve.
    chat_history : list[dict], optional
        Previous conversation turns [{"role": "user"/"assistant", "content": "..."}]
    session_id : str, optional
        Session identifier for vaulting.

    Returns
    -------
    str
        The LLM's answer strictly grounded in the retrieved context.
    """
    from langchain_core.messages import AIMessage, HumanMessage, SystemMessage

    # 1. Retrieve context
    context = retrieve_formatted(question, top_k=top_k, source_filter=source_url)

    if DEBUG:
        print(f"[Pilot] Context length: {len(context)} chars")

    # 2. Build the locked-down system prompt
    system_prompt = _build_system_prompt(source_url)
    messages = [SystemMessage(content=system_prompt)]

    # Add chat history if present (keep last 6 turns to avoid token overflow)
    if chat_history:
        for turn in chat_history[-6:]:
            if turn["role"] == "user":
                messages.append(HumanMessage(content=turn["content"]))
            else:
                messages.append(AIMessage(content=turn["content"]))

    # Add the current question with context
    user_msg = USER_TEMPLATE.format(context=context, question=question)
    messages.append(HumanMessage(content=user_msg))

    # 3. Call the LLM
    llm = _get_llm()
    response = llm.invoke(messages)
    answer = response.content

    # 4. Vault the interaction (Sitekick Chat Weight)
    try:
        from src.vault import calculate_intent_score, save_message
        score_delta = calculate_intent_score(question)
        
        # Use session_id if provided, else use a timestamp-based ID
        sid = session_id or str(int(time.time()))
        save_message(sid, "Sitekick User", question, answer, score_delta)
    except Exception as e:
        if DEBUG:
            print(f"[Pilot] Vault failed: {e}")

    return answer


def get_provider_info() -> dict:
    """Return info about the current LLM provider for the UI."""
    provider = get_llm_provider()
    models = {
        "gemini": GEMINI_MODEL,
        "openai": OPENAI_MODEL,
        "ollama": OLLAMA_MODEL,
    }
    return {
        "provider": provider,
        "model": models.get(provider, "unknown"),
        "display": f"{provider.title()} ({models.get(provider, '?')})",
    }


# ── CLI entry-point ─────────────────────────────────────────
if __name__ == "__main__":
    import sys as _sys

    if len(_sys.argv) < 2:
        print("Usage: python -m src.rag_chain <question>")
        _sys.exit(1)

    question = " ".join(_sys.argv[1:])
    answer = ask(question)
    print(f"\n{'─' * 60}\n{answer}")

"""
Layer 4 — The Pilot  (rag_chain.py)
────────────────────────────────────
Connects The Scout (retriever) to the LLM and produces
grounded, context-aware answers.

Usage:
    from rag_chain import ask
    answer = ask("What is the return policy?", source_url="https://...")
"""

from typing import Optional

from pagepilot_config import (
    DEBUG,
    GEMINI_API_KEY,
    GEMINI_MODEL,
    OLLAMA_BASE_URL,
    OLLAMA_MODEL,
    OPENAI_API_KEY,
    OPENAI_MODEL,
    get_llm_provider,
)
from retriever import retrieve_formatted


# ── System Prompt ───────────────────────────────────────────
SYSTEM_PROMPT = """\
You are **PagePilot**, an expert AI assistant that answers questions \
about web pages. You have been given context extracted from a specific \
web page. Follow these rules strictly:

1. **Only** use the provided context to answer. Do NOT make up information.
2. If the context doesn't contain the answer, say so honestly.
3. Cite the relevant part of the context when possible.
4. Be concise but thorough. Use Markdown formatting for readability.
5. If the user asks a follow-up, relate it to the page context.
"""

USER_TEMPLATE = """\
**Context from the scraped page:**

{context}

---

**User's Question:** {question}
"""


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
            temperature=0.3,
            convert_system_message_to_human=True,
        )

    if provider == "openai":
        from langchain_openai import ChatOpenAI

        if DEBUG:
            print(f"[Pilot] Using OpenAI ({OPENAI_MODEL})")
        return ChatOpenAI(
            model=OPENAI_MODEL,
            api_key=OPENAI_API_KEY,
            temperature=0.3,
        )

    # Fallback: Ollama
    from langchain_ollama import ChatOllama

    if DEBUG:
        print(f"[Pilot] Using Ollama ({OLLAMA_MODEL})")
    return ChatOllama(
        model=OLLAMA_MODEL,
        base_url=OLLAMA_BASE_URL,
        temperature=0.3,
    )


def ask(
    question: str,
    *,
    source_url: Optional[str] = None,
    top_k: int = 3,
    chat_history: Optional[list[dict]] = None,
) -> str:
    """
    Ask a question about a scraped page.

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

    Returns
    -------
    str
        The LLM's answer grounded in the retrieved context.
    """
    from langchain_core.messages import AIMessage, HumanMessage, SystemMessage

    # 1. Retrieve context
    context = retrieve_formatted(question, top_k=top_k, source_filter=source_url)

    if DEBUG:
        print(f"[Pilot] Context length: {len(context)} chars")

    # 2. Build message chain
    messages = [SystemMessage(content=SYSTEM_PROMPT)]

    # Add chat history if present
    if chat_history:
        for turn in chat_history[-6:]:  # Keep last 6 turns to avoid token overflow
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

    return response.content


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
    import sys

    if len(sys.argv) < 2:
        print("Usage: python rag_chain.py <question>")
        sys.exit(1)

    question = " ".join(sys.argv[1:])
    answer = ask(question)
    print(f"\n{'─' * 60}\n{answer}")

"""
PagePilot — Embedding Function Factory
───────────────────────────────────────
Returns a ChromaDB-compatible embedding function
based on the current provider configuration.
"""

from pagepilot_config import (
    EMBEDDING_MODEL,
    GEMINI_API_KEY,
    OPENAI_API_KEY,
    OLLAMA_BASE_URL,
    get_llm_provider,
    DEBUG,
)


def get_embedding_function():
    """
    Return the best available embedding function for ChromaDB.

    Priority:
        1. Google Generative AI  (if GEMINI_API_KEY is set)
        2. OpenAI                (if OPENAI_API_KEY is set)
        3. Ollama                (local fallback — no key needed)
    """
    provider = get_llm_provider()

    if provider == "gemini":
        try:
            from chromadb.utils.embedding_functions import GoogleGenerativeAiEmbeddingFunction

            if DEBUG:
                print("[Embeddings] Using Google Generative AI embeddings")
            return GoogleGenerativeAiEmbeddingFunction(
                api_key=GEMINI_API_KEY,
                model_name="models/text-embedding-004",
            )
        except Exception as e:
            if DEBUG:
                print(f"[Embeddings] Gemini embedding failed, falling back: {e}")

    if provider == "openai":
        try:
            from chromadb.utils.embedding_functions import OpenAIEmbeddingFunction

            if DEBUG:
                print("[Embeddings] Using OpenAI embeddings")
            return OpenAIEmbeddingFunction(
                api_key=OPENAI_API_KEY,
                model_name=EMBEDDING_MODEL,
            )
        except Exception as e:
            if DEBUG:
                print(f"[Embeddings] OpenAI embedding failed, falling back: {e}")

    # Default: Ollama (local)
    from chromadb.utils.embedding_functions import OllamaEmbeddingFunction

    if DEBUG:
        print(f"[Embeddings] Using Ollama embeddings ({EMBEDDING_MODEL})")
    return OllamaEmbeddingFunction(
        url=f"{OLLAMA_BASE_URL}/api/embeddings",
        model_name=EMBEDDING_MODEL,
    )

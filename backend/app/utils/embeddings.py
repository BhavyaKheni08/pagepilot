"""
Embedding Function Factory
==========================
Returns a LangChain-compatible embedding model based on configuration.
"""

from langchain_core.embeddings import Embeddings
from app.config.settings import settings

def get_embedding_model() -> Embeddings:
    """
    Return the configured embedding model instance.
    """
    provider = settings.LLM_PROVIDER
    
    if provider == "openai":
        from langchain_openai import OpenAIEmbeddings
        return OpenAIEmbeddings(
            model=settings.EMBEDDING_MODEL,
            api_key=settings.OPENAI_API_KEY
        )
        
    if provider == "gemini":
        from langchain_google_genai import GoogleGenerativeAIEmbeddings
        return GoogleGenerativeAIEmbeddings(
            model="models/embedding-001", # standard gemini embedding
            google_api_key=settings.GEMINI_API_KEY
        )
        
    # Default: Ollama
    from langchain_ollama import OllamaEmbeddings
    return OllamaEmbeddings(
        base_url=settings.OLLAMA_BASE_URL,
        model=settings.EMBEDDING_MODEL
    )

"""
LLM Factory
===========
Provides a configured Chat model based on settings.
"""

from langchain_core.language_models.chat_models import BaseChatModel
from app.config.settings import settings

def get_chat_model(json_mode: bool = False) -> BaseChatModel:
    """
    Return the configured Chat model (OpenAI, Gemini, Ollama).
    """
    provider = settings.LLM_PROVIDER
    
    if provider == "openai":
        from langchain_openai import ChatOpenAI
        return ChatOpenAI(
            model=settings.OPENAI_MODEL,
            api_key=settings.OPENAI_API_KEY,
            model_kwargs={"response_format": {"type": "json_object"}} if json_mode else {}
        )
        
    if provider == "gemini":
        from langchain_google_genai import ChatGoogleGenerativeAI
        return ChatGoogleGenerativeAI(
            model=settings.GEMINI_MODEL,
            google_api_key=settings.GEMINI_API_KEY,
            convert_system_message_to_human=True
        )

    # Default: Ollama
    from langchain_ollama import ChatOllama
    return ChatOllama(
        base_url=settings.OLLAMA_BASE_URL,
        model=settings.OLLAMA_MODEL,
        format="json" if json_mode else None
    )

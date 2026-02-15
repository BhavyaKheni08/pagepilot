"""
Researcher Node — Knowledge Retrieval Layer
===========================================
Retrieves context from pgvector using Hybrid Search (Vector + BM25)
and generates a grounded draft response.
"""

import logging
from typing import Any

from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser

from app.database.vector_store import VectorStore
from app.utils.llm import get_chat_model
from app.utils.embeddings import get_embedding_model
from app.graph.state import SitekickState

logger = logging.getLogger(__name__)

async def research_node(state: SitekickState) -> dict[str, Any]:
    """
    Retrieve relevant chunks and draft a response.
    """
    user_message = state.get("user_message", "")
    correction = state.get("correction_instruction", "")
    
    # 1. Retrieval
    store = VectorStore()
    embeddings = get_embedding_model()
    
    # Query refinement if correction exists
    query = user_message
    if correction:
        logger.info(f"Researcher │ Responding to correction: {correction}")
        # In a real app, you might use an LLM to "rewrite" the query based on correction
        # For now, we'll just log it.
    
    # Generate query embedding
    query_vector = embeddings.embed_query(query)
    
    # Extract site_id from metadata if available
    site_id = state.get("metadata", {}).get("site_id")

    # Hybrid Search
    logger.info(f"Researcher │ Performing hybrid search for: {query} (site_id={site_id})")
    chunks = await store.hybrid_search(
        query_text=query,
        query_embedding=query_vector,
        top_k=5,
        source_url_filter=site_id
    )
    
    # 2. Synthesis
    context_text = "\n\n".join([
        f"SOURCE: {c['source_url']}\nCONTENT: {c['content']}" 
        for c in chunks
    ])
    
    system_prompt = (
        "You are the Researcher for Sitekick, an autonomous site representative.\n"
        "Your goal is to answer the user's question using ONLY the provided SOURCE CONTENT.\n\n"
        "GUIDELINES:\n"
        "- Be factual and professional.\n"
        "- If the answer is not in the content, say you don't know.\n"
        "- Cite sources if helpful.\n"
        "- If you are following a CORRECTION INSTRUCTION, ensure you address it specifically.\n\n"
        "SOURCE CONTENT:\n"
        "{context}"
    )
    
    if correction:
        system_prompt += f"\n\nCORRECTION INSTRUCTION: {correction}"
        
    prompt = ChatPromptTemplate.from_messages([
        ("system", system_prompt),
        ("user", "{input}")
    ])
    
    llm = get_chat_model()
    chain = prompt | llm | StrOutputParser()
    
    logger.info("Researcher │ Synthesizing response...")
    draft = await chain.ainvoke({"input": user_message, "context": context_text})
    
    return {
        "retrieved_chunks": chunks,
        "draft_response": draft,
        "status": "in_progress"
    }

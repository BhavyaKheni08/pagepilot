"""
Researcher Agent
================
Retrieves relevant information from the pgvector knowledge base
and synthesizes an answer grounded in the site's content.
"""

from __future__ import annotations

from typing import Any


from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from app.utils.embeddings import get_embedding_model


class ResearcherAgent:
    """
    Performs RAG (Retrieval-Augmented Generation) against the
    pgvector store and returns a grounded, cited response.
    """

    def __init__(self, llm: Any, vector_store: Any) -> None:
        self.llm = llm
        self.vector_store = vector_store
        self.embedding_model = get_embedding_model()

    async def research(self, query: str, top_k: int = 5) -> dict:
        """
        Returns:
          - answer: str
          - sources: list[dict]  (page URL, chunk text, similarity score)
        """
        # 1. Multi-Query Generation
        queries = await self._generate_queries(query)
        queries.append(query) # Include original query
        
        # 2. Retrieval & Deduplication
        all_results = []
        seen_ids = set()
        
        # Search for each query variation
        for q in queries:
            try:
                vec = self.embedding_model.embed_query(q)
                results = await self.vector_store.similarity_search(vec, top_k=top_k)
                
                for res in results:
                    chunk_id = res['id']
                    if chunk_id not in seen_ids:
                        seen_ids.add(chunk_id)
                        all_results.append(res)
            except Exception as e:
                print(f"Search failed for query '{q}': {e}")

        # Sort by score (descending) and take top_k
        all_results.sort(key=lambda x: x.get('score', 0), reverse=True)
        top_results = all_results[:top_k]
        
        # 3. Synthesis
        context = "\n\n".join([
            f"Source: {r.get('source_url', 'Unknown')}\nContent: {r.get('content', '')}" 
            for r in top_results
        ])
        
        if not top_results:
            return {"answer": "I could not find any relevant information in the knowledge base.", "sources": []}

        answer = await self._generate_answer(query, context)
        
        return {
            "answer": answer,
            "sources": top_results
        }
    
    async def _generate_queries(self, original_query: str) -> list[str]:
        """Generate 3 search query variations using HyDE/Multi-query approach."""
        prompt = ChatPromptTemplate.from_template(
            """You are an AI assistant.
            Generate 3 different search queries based on the following user question to retrieve relevant documents.
            Return the queries as a newline-separated list.
            Do not include numbering or bullet points.
            
            User Question: {question}"""
        )
        chain = prompt | self.llm | StrOutputParser()
        try:
            response = await chain.ainvoke({"question": original_query})
            queries = [q.strip() for q in response.split("\n") if q.strip()]
            return queries[:3]
        except Exception:
            return []

    async def _generate_answer(self, query: str, context: str) -> str:
        """Synthesize an answer using only the provided context."""
        prompt = ChatPromptTemplate.from_template(
            """You are a helpful assistant.
            Answer the user's question using ONLY the provided context.
            If the answer is not in the context, say "I don't know".
            
            Context:
            {context}
            
            Question: {question}
            Answer:"""
        )
        chain = prompt | self.llm | StrOutputParser()
        return await chain.ainvoke({"question": query, "context": context})


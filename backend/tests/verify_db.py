import asyncio
import sys
import os

# Add backend to path
sys.path.append(os.path.join(os.getcwd(), "backend"))

from app.database.vector_store import VectorStore
from app.config.settings import settings

async def verify_hybrid_search():
    print("🧪 Verifying VectorStore & Hybrid Search...")
    
    store = VectorStore()
    
    # 1. Initialize & Bootstrap
    print("Step 1: Initializing pool and ensuring table...")
    VectorStore.initialize_pool()
    await store.ensure_table()
    
    # 2. Add Test Data
    print("Step 2: Upserting test documents...")
    test_url = "https://test.sitekick.ai"
    texts = [
        "Sitekick is an autonomous site representative.",
        "The pricing for the Pro plan is $99/month.",
        "Sitekick uses Llama 3.2 Vision for multimodal analysis."
    ]
    # Simple mock embeddings
    embeddings = [[0.1] * settings.EMBEDDING_DIMENSIONS for _ in texts]
    metadatas = [
        {"content_hash": "h1", "title": "About"},
        {"content_hash": "h2", "title": "Pricing"},
        {"content_hash": "h3", "title": "Vision"}
    ]
    
    await store.upsert_documents(texts, embeddings, metadatas, test_url)
    
    # 3. Test Hybrid Search
    print("Step 3: Performing Hybrid Search for 'pricing'...")
    results = await store.hybrid_search(
        query_text="pricing",
        query_embedding=[0.1] * settings.EMBEDDING_DIMENSIONS,
        top_k=2
    )
    
    for i, res in enumerate(results):
        print(f"[{i+1}] {res['source_url']} │ {res['content'][:50]}...")
    
    if any("pricing" in r["content"].lower() for r in results):
        print("✅ Hybrid Search found the keyword match!")
    else:
        print("❌ Hybrid Search failed to find keyword match.")
        
    # 4. Success-Cleanup
    VectorStore.close_pool()
    print("✨ Verification complete.")

if __name__ == "__main__":
    asyncio.run(verify_hybrid_search())

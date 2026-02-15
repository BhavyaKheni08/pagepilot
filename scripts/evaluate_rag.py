"""
RAG Evaluation Script
=====================
Measures Hit Rate and Mean Reciprocal Rank (MRR) of the retrieval system
against a "Golden Dataset" of questions and known-correct chunks.

Usage:
    python scripts/evaluate_rag.py
"""

import asyncio
import json
import logging
import os
import sys
from pathlib import Path

# Add backend to sys.path
BACKEND_DIR = Path(__file__).resolve().parent.parent / "backend"
sys.path.append(str(BACKEND_DIR))

try:
    from app.database.vector_store import VectorStore
    from app.config.settings import settings
except ImportError as e:
    print(f"Error importing backend modules: {e}")
    sys.exit(1)

# Configure logging
logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)


async def evaluate(dataset_path: Path):
    if not dataset_path.exists():
        logger.error(f"Dataset not found: {dataset_path}")
        return

    with open(dataset_path, "r") as f:
        dataset = json.load(f)

    logger.info(f"Loaded {len(dataset)} questions from {dataset_path.name}")
    
    # Initialize VectorStore
    store = VectorStore()
    
    # Initialize Embedding Model
    from app.utils.embeddings import get_embedding_model
    embedding_model = get_embedding_model()
    
    total_questions = len(dataset)
    hits = 0
    mrr_sum = 0.0

    for item in dataset:
        question = item["question"]
        ground_truth_context = item["ground_truth_context"] # unique string or ID to match
        
        # In a real scenario, use actual embedding model
        try:
            query_vec = embedding_model.embed_query(question)
        except Exception as e:
            logger.error(f"Embedding failed for '{question}': {e}")
            continue
        
        try:
            results = await store.similarity_search(query_vec, top_k=5)
        except Exception as e:
            logger.error(f"Search failed for '{question}': {e}")
            continue
            
        # Check for hit
        found = False
        rank = 0
        for i, res in enumerate(results):
            # Evaluate based on content match or source_url match
            # Ideally, ground_truth_context should be a substring of res['content']
            if ground_truth_context in res['content']:
                found = True
                rank = i + 1
                break
        
        if found:
            hits += 1
            mrr_sum += 1.0 / rank
            logger.info(f"✅ Hit at rank {rank}: {question}")
        else:
            logger.info(f"❌ Miss: {question}")

    hit_rate = hits / total_questions if total_questions > 0 else 0
    mrr = mrr_sum / total_questions if total_questions > 0 else 0
    
    logger.info("=" * 40)
    logger.info(f"Evaluation Complete")
    logger.info(f"Hit Rate: {hit_rate:.2%}")
    logger.info(f"MRR:      {mrr:.4f}")
    logger.info("=" * 40)


if __name__ == "__main__":
    dataset_file = Path(__file__).parent / "golden_dataset.json"
    asyncio.run(evaluate(dataset_file))

"""
Ingestion Pipeline
==================
Entry point for the crawling and ingestion process.
Delegates to SitekickCrawlManager.
"""

import asyncio
import logging
import sys
from app.ingestion.manager import SitekickCrawlManager

logger = logging.getLogger(__name__)

class IngestionPipeline:
    def __init__(self):
        self.manager = SitekickCrawlManager(max_depth=3, max_pages=30)

    async def run(self, url: str):
        """
        Run the recursive ingestion pipeline.
        """
        logger.info(f"Starting pipeline for: {url}")
        await self.manager.run(url)

if __name__ == "__main__":
    # Allow running this file directly for testing
    if len(sys.argv) > 1:
        target_url = sys.argv[1]
        pipeline = IngestionPipeline()
        asyncio.run(pipeline.run(target_url))
    else:
        print("Usage: python -m app.ingestion.pipeline <url>")

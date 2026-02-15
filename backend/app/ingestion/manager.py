"""
Sitekick Crawl Manager
======================
Orchestrates recursive crawling, vision analysis, chunking, and storage.
"""

import asyncio
import logging
from urllib.parse import urlparse, urljoin
from typing import Set, List

from crawl4ai import AsyncWebCrawler, BrowserConfig, CrawlerRunConfig, CacheMode
from crawl4ai.extraction_strategy import LLMExtractionStrategy

from app.ingestion.chunker import Chunker
from app.database.vector_store import VectorStore
from app.services.vision_service import VisionProcessor
from app.utils.embeddings import get_embedding_model

logger = logging.getLogger(__name__)

class SitekickCrawlManager:
    def __init__(self, max_depth: int = 3, max_pages: int = 30):
        self.max_depth = max_depth
        self.max_pages = max_pages
        self.visited: Set[str] = set()
        
        self.chunker = Chunker()
        self.vector_store = VectorStore()
        self.vision_processor = VisionProcessor()
        self.embedding_model = get_embedding_model()

    async def run(self, start_url: str):
        """
        Start the recursive crawl from the given URL using batch concurrency.
        """
        domain = urlparse(start_url).netloc
        self.visited.add(start_url)
        
        # Parallelization settings
        concurrency_limit = 5 
        semaphore = asyncio.Semaphore(concurrency_limit)
        
        # Queue for current depth level
        current_layer = [start_url]
        depth = 0
        pages_crawled = 0
        self.visual_chunks_count = 0

        # Configure Crawler
        browser_cfg = BrowserConfig(headless=True, verbose=True)
        run_cfg = CrawlerRunConfig(
            cache_mode=CacheMode.BYPASS,
            word_count_threshold=50
        )

        async with AsyncWebCrawler(config=browser_cfg) as crawler:
            while current_layer and depth <= self.max_depth and pages_crawled < self.max_pages:
                logger.info(f"Layer {depth}: Processing {len(current_layer)} URLs")
                
                # Prepare tasks for the current layer
                tasks = []
                for url in current_layer:
                    if pages_crawled >= self.max_pages:
                        break
                    tasks.append(self._crawl_and_process(crawler, url, depth, run_cfg, semaphore, domain))
                    pages_crawled += 1
                
                # Execute layer in parallel
                results = await asyncio.gather(*tasks)
                
                # Collect next layer of URLs
                next_layer = []
                for discovered_links in results:
                    for link in discovered_links:
                        if link not in self.visited:
                            self.visited.add(link)
                            next_layer.append(link)
                
                current_layer = next_layer
                depth += 1

        logger.info(f"Crawl completed. Total depth reached: {depth - 1}")
        
        # Return aggregate stats for the start_url
        chunks_count = await self.vector_store.count()
        return {
            "source_url": start_url,
            "chunks": chunks_count,
            "visual_chunks": self.visual_chunks_count,
            "word_count": 0     # Backend doesn't strictly track total word count yet
        }

    async def _crawl_and_process(
        self, 
        crawler: AsyncWebCrawler, 
        url: str, 
        depth: int, 
        config: CrawlerRunConfig,
        semaphore: asyncio.Semaphore,
        domain: str
    ) -> List[str]:
        """ Helper to crawl a single page, process it, and return new links. """
        async with semaphore:
            logger.info(f"Crawling {url} (Depth {depth})")
            discovered_links = []
            
            try:
                # 1. Crawl
                result = await crawler.arun(url=url, config=config)
                
                if not result.success:
                    logger.error(f"Failed to crawl {url}: {result.error_message}")
                    return []
                    
                # 2. Process Content & Vision
                markdown = result.markdown
                visual_chunks = 0
                
                # --- [RELIABILITY FIX] --- 
                # We try to enhance with Vision, but we NEVER let it stop the text ingestion.
                try:
                    markdown, visual_chunks = await self._process_images(markdown, url)
                    self.visual_chunks_count += visual_chunks
                except Exception as ve:
                    logger.warning(f"Vision enrichment skipped for {url} due to error: {ve}. Proceeding with text only.")
                
                # --- [DATA BACKUP] ---
                # Save the markdown to a local file in 'data/' directory as requested
                try:
                    import os
                    import hashlib
                    os.makedirs("data", exist_ok=True)
                    safe_filename = url.replace("https://", "").replace("http://", "").replace("/", "_")[:50]
                    file_hash = hashlib.md5(url.encode()).hexdigest()[:8]
                    filepath = f"data/{safe_filename}_{file_hash}.md"
                    with open(filepath, "w", encoding="utf-8") as f:
                        f.write(f"--- SOURCE: {url} ---\n\n" + markdown)
                    logger.info(f"💾 Scraped data saved to local file: {filepath}")
                except Exception as fe:
                    logger.error(f"Failed to save local file for {url}: {fe}")

                # 3. Chunk
                chunks = self.chunker.split(markdown, url)
                
                # 4. Embed & Store
                if chunks:
                    texts = [c["text"] for c in chunks]
                    metadatas = [c["metadata"] for c in chunks]
                    
                    if texts:
                        embeddings = self.embedding_model.embed_documents(texts)
                        await self.vector_store.upsert_documents(
                            texts=texts, 
                            embeddings=embeddings, 
                            metadatas=metadatas, 
                            source_url=url
                        )
                    logger.info(f"✅ Successfully ingested {len(chunks)} text chunks for {url}")
                
                # 5. Discover Links
                if depth < self.max_depth:
                    internal_links = result.links.get("internal", [])
                    for link in internal_links:
                        href = link.get("href") if isinstance(link, dict) else link
                        if href and self._is_valid_internal(href, domain):
                            discovered_links.append(href)
                            
            except Exception as e:
                logger.error(f"Error processing {url}: {e}")
                
            return discovered_links

    async def _process_images(self, markdown: str, base_url: str) -> (str, int):
        """
        Find images in markdown, analyze them if alt text is missing, 
        and update the markdown with the description.
        Returns (updated_markdown, count_of_analyzed_images)
        """
        import re
        from urllib.parse import urljoin
        
        # Regex for ![alt](url)
        image_pattern = re.compile(r'!\[(.*?)\]\((.*?)\)')
        
        matches = image_pattern.findall(markdown)
        if not matches:
            return markdown, 0
            
        new_markdown = markdown
        visual_count = 0
        
        for alt, src in matches:
            # If alt is empty or very short, analyze
            if len(alt.strip()) < 5:
                # Ensure src is absolute
                absolute_src = urljoin(base_url, src)
                logger.info(f"Analyzing image: {absolute_src}")
                description = await self.vision_processor.analyze_image(absolute_src)
                if description:
                    visual_count += 1
                    original_tag = f"![{alt}]({src})"
                    new_tag = f"![{description}]({src})\n> *Visual Context: {description}*"
                    new_markdown = new_markdown.replace(original_tag, new_tag)
        
        return new_markdown, visual_count

        logger.info(f"Crawl completed. Pages: {pages_crawled}")

    def _is_valid_internal(self, url: str, original_domain: str) -> bool:
        """Check if URL belongs to the same domain and hasn't been visited."""
        try:
            parsed = urlparse(url)
            return parsed.netloc == original_domain or not parsed.netloc
        except:
            return False

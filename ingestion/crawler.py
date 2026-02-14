"""
Sitekick — Recursive Site Crawler (Crawl4AI)
===============================================
Crawls a target website using AsyncWebCrawler, stays within
the same domain, respects depth limits, and returns clean
Markdown for every discovered page.
"""

from __future__ import annotations

import asyncio
import logging
import re
from datetime import datetime, timezone
from typing import Any
from urllib.parse import urljoin, urlparse

from crawl4ai import AsyncWebCrawler, BrowserConfig, CrawlerRunConfig

import sys, os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from config.settings import settings

logger = logging.getLogger(__name__)

# ── Paths to skip during crawl ──────────────────────────────
IGNORED_PATH_SEGMENTS: set[str] = {
    "login", "logout", "signup", "register", "signin",
    "admin", "cart", "checkout", "account",
    "tags", "tag", "category", "categories",
    "feed", "rss", "atom", "sitemap",
    "wp-admin", "wp-login", "wp-json",
    "search", "print", "share",
}

IGNORED_EXTENSIONS: set[str] = {
    ".pdf", ".png", ".jpg", ".jpeg", ".gif", ".svg",
    ".css", ".js", ".ico", ".woff", ".woff2", ".ttf",
    ".mp4", ".mp3", ".zip", ".tar", ".gz",
}


class SiteCrawler:
    """
    Recursively crawls a domain using Crawl4AI's AsyncWebCrawler.
    Converts each page to clean Markdown, respects depth and
    max-page limits, and stays within the seed domain.
    """

    def __init__(
        self,
        base_url: str,
        max_pages: int | None = None,
        depth: int = 2,
        concurrency: int = 5,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.max_pages = max_pages or settings.CRAWL_MAX_PAGES
        self.depth = depth
        self.concurrency = concurrency

        parsed = urlparse(self.base_url)
        self.allowed_domain = parsed.netloc.lower()

        # State
        self._visited: set[str] = set()
        self._results: list[dict[str, Any]] = []
        self._semaphore = asyncio.Semaphore(concurrency)

    # ── Public API ──────────────────────────────────────────
    async def crawl(self) -> list[dict[str, Any]]:
        """
        Entry-point: crawl the site starting from *base_url*.

        Returns
        -------
        list[dict]
            Each dict contains:
              - url       : str   — canonical page URL
              - title     : str   — page <title>
              - markdown  : str   — full page content as Markdown
              - metadata  : dict  — depth, crawled_at, links_found
        """
        logger.info(
            "Starting crawl │ domain=%s │ depth=%d │ max_pages=%d",
            self.allowed_domain, self.depth, self.max_pages,
        )

        browser_cfg = BrowserConfig(headless=True, verbose=False)
        crawl_cfg = CrawlerRunConfig(
            wait_until="domcontentloaded",
            page_timeout=90000,
            word_count_threshold=10,       # skip pages with barely any content
            excluded_tags=["nav", "footer", "header", "aside"],
        )

        async with AsyncWebCrawler(config=browser_cfg) as crawler:
            await self._crawl_recursive(
                crawler=crawler,
                crawl_cfg=crawl_cfg,
                url=self.base_url,
                current_depth=0,
            )

        logger.info("Crawl complete │ pages_collected=%d", len(self._results))
        return self._results

    # ── Internals ───────────────────────────────────────────
    async def _crawl_recursive(
        self,
        crawler: AsyncWebCrawler,
        crawl_cfg: CrawlerRunConfig,
        url: str,
        current_depth: int,
    ) -> None:
        """DFS-style recursive crawl with concurrency gating."""
        normalised = self._normalise_url(url)

        # Guard: already visited, depth exceeded, or page budget hit
        if normalised in self._visited:
            return
        if current_depth > self.depth:
            return
        if len(self._results) >= self.max_pages:
            return

        self._visited.add(normalised)

        async with self._semaphore:
            try:
                result = await crawler.arun(url=normalised, config=crawl_cfg)
            except Exception as exc:
                logger.warning("Failed to crawl %s: %s", normalised, exc)
                return

        # Validate result
        if not result.success:
            logger.warning("Crawl unsuccessful for %s: %s", normalised, getattr(result, "error_message", "unknown"))
            return

        markdown = (result.markdown or "").strip()
        if not markdown:
            logger.debug("Skipping %s — empty markdown", normalised)
            return

        # Collect discovered links for recursive descent
        discovered_links: list[str] = []
        internal_links = getattr(result, "links", {})

        # Crawl4AI returns links as {"internal": [...], "external": [...]}
        raw_internal = internal_links.get("internal", []) if isinstance(internal_links, dict) else []
        for link_obj in raw_internal:
            href = link_obj.get("href", "") if isinstance(link_obj, dict) else str(link_obj)
            if href:
                absolute = urljoin(normalised, href)
                if self._is_valid_target(absolute):
                    discovered_links.append(absolute)

        # Store this page
        page_data: dict[str, Any] = {
            "url": normalised,
            "title": getattr(result, "title", "") or self._extract_title(markdown),
            "markdown": markdown,
            "metadata": {
                "depth": current_depth,
                "crawled_at": datetime.now(timezone.utc).isoformat(),
                "links_found": len(discovered_links),
            },
        }
        self._results.append(page_data)
        logger.info(
            "Crawled [%d/%d] depth=%d │ %s",
            len(self._results), self.max_pages, current_depth, normalised,
        )

        # Recurse into discovered links (concurrently via gather)
        if current_depth < self.depth and len(self._results) < self.max_pages:
            tasks = [
                self._crawl_recursive(crawler, crawl_cfg, link, current_depth + 1)
                for link in discovered_links
            ]
            await asyncio.gather(*tasks, return_exceptions=True)

    # ── URL Helpers ─────────────────────────────────────────
    def _normalise_url(self, url: str) -> str:
        """Strip fragments and trailing slashes for dedup."""
        parsed = urlparse(url)
        path = parsed.path.rstrip("/") or "/"
        return f"{parsed.scheme}://{parsed.netloc}{path}"

    def _is_valid_target(self, url: str) -> bool:
        """
        Returns True if *url* belongs to the same domain, is not
        in the ignore-list, and has no binary file extension.
        """
        parsed = urlparse(url)

        # Same domain only
        if parsed.netloc.lower() != self.allowed_domain:
            return False

        path_lower = parsed.path.lower()

        # Reject binary / asset extensions
        for ext in IGNORED_EXTENSIONS:
            if path_lower.endswith(ext):
                return False

        # Reject non-content path segments
        segments = [s for s in path_lower.split("/") if s]
        for seg in segments:
            if seg in IGNORED_PATH_SEGMENTS:
                return False

        return True

    @staticmethod
    def _extract_title(markdown: str) -> str:
        """Pull the first H1 from Markdown as a fallback title."""
        match = re.search(r"^#\s+(.+)$", markdown, re.MULTILINE)
        return match.group(1).strip() if match else "Untitled"


# ── Convenience runner ──────────────────────────────────────
async def run_crawler(
    base_url: str,
    max_pages: int | None = None,
    depth: int = 2,
) -> list[dict[str, Any]]:
    """
    Convenience function — create a SiteCrawler and run it.

    >>> pages = asyncio.run(run_crawler("https://example.com", depth=2))
    """
    crawler = SiteCrawler(base_url=base_url, max_pages=max_pages, depth=depth)
    return await crawler.crawl()

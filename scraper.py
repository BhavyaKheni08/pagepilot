"""
Layer 1 — The Sensor  (scraper.py)
───────────────────────────────────
Converts a live URL into clean Markdown using Crawl4AI.

Usage:
    from scraper import scrape_url
    md_path = await scrape_url("https://example.com")
"""

import asyncio
import hashlib
import re
from datetime import datetime, timezone
from pathlib import Path

from sitekick_config import DATA_DIR, DEBUG


def _slug(url: str) -> str:
    """Create a filesystem-safe slug from a URL."""
    clean = re.sub(r"https?://", "", url)
    clean = re.sub(r"[^\w\-.]", "_", clean).strip("_")
    short_hash = hashlib.md5(url.encode()).hexdigest()[:8]
    return f"{clean[:80]}_{short_hash}"


async def scrape_url(url: str, *, force: bool = False) -> Path:
    """
    Scrape a URL and save the result as a Markdown file.

    Parameters
    ----------
    url : str
        The target URL to scrape.
    force : bool
        If True, re-scrape even if a cached version exists.

    Returns
    -------
    Path
        Absolute path to the saved .md file.
    """
    from crawl4ai import AsyncWebCrawler, BrowserConfig, CrawlerRunConfig

    slug = _slug(url)
    md_path = DATA_DIR / f"{slug}.md"

    # Return cached version if it exists and force is False
    if md_path.exists() and not force:
        if DEBUG:
            print(f"[Sensor] Cache hit: {md_path.name}")
        return md_path

    if DEBUG:
        print(f"[Sensor] Crawling: {url}")

    browser_cfg = BrowserConfig(
        headless=True,
        verbose=False,
    )
    run_cfg = CrawlerRunConfig(
        wait_until="domcontentloaded",
        page_timeout=90000,
        word_count_threshold=10,
        remove_overlay_elements=True,
    )

    async with AsyncWebCrawler(config=browser_cfg) as crawler:
        result = await crawler.arun(url=url, config=run_cfg)

        if not result.success:
            raise RuntimeError(
                f"Crawl failed for {url}: {result.error_message}"
            )

        # Write the clean markdown
        header = (
            f"<!-- Sitekick Scrape -->\n"
            f"<!-- URL: {url} -->\n"
            f"<!-- Date: {datetime.now(timezone.utc).isoformat()} -->\n\n"
        )
        md_path.write_text(header + result.markdown, encoding="utf-8")

        if DEBUG:
            word_count = len(result.markdown.split())
            print(f"[Sensor] ✓ Saved {word_count:,} words → {md_path.name}")

    return md_path


def scrape_url_sync(url: str, *, force: bool = False) -> Path:
    """Synchronous wrapper for scrape_url."""
    return asyncio.get_event_loop().run_until_complete(
        scrape_url(url, force=force)
    )


# ── CLI entry-point ─────────────────────────────────────────
if __name__ == "__main__":
    import sys

    if len(sys.argv) < 2:
        print("Usage: python scraper.py <URL>")
        sys.exit(1)

    target = sys.argv[1]
    path = asyncio.run(scrape_url(target, force=True))
    print(f"Done → {path}")

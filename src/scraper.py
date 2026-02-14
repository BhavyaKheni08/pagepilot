"""
Layer 1 — The Sensor  (src/scraper.py)
───────────────────────────────────────
High-fidelity scraper using Crawl4AI.

Phase 3 upgrade: also extracts image metadata for the Vision Worker.

Returns:
    ScrapeResult dataclass with .md_path, .images, .word_count
"""

import asyncio
import hashlib
import re
import sys
import os
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from sitekick_config import DATA_DIR, DEBUG

# Settings
MIN_WORD_THRESHOLD = 30


@dataclass
class ScrapeResult:
    """Result container from scraping a URL."""
    md_path: Path
    images: list[dict] = field(default_factory=list)
    word_count: int = 0
    cached: bool = False


def _slug(url: str) -> str:
    """Create a filesystem-safe slug from a URL."""
    clean = re.sub(r"https?://", "", url)
    clean = re.sub(r"[^\w\-.]", "_", clean).strip("_")
    short_hash = hashlib.md5(url.encode()).hexdigest()[:8]
    return f"{clean[:80]}_{short_hash}"


async def _crawl_once(url: str, *, mode: str = "focused") -> tuple[str, list[dict]]:
    """
    Execute a single crawl pass.
    Returns (markdown, images) tuple.
    """
    from crawl4ai import AsyncWebCrawler, BrowserConfig, CrawlerRunConfig
    from crawl4ai.content_filter_strategy import PruningContentFilter
    from crawl4ai.markdown_generation_strategy import DefaultMarkdownGenerator

    browser_cfg = BrowserConfig(headless=True, verbose=False)

    run_kwargs = dict(
        wait_until="domcontentloaded" if mode != "safe" else "commit",
        page_timeout=90000,
        delay_before_return_html=2.0,
    )

    if mode != "safe":
        content_filter = PruningContentFilter(
            threshold=0.42,
            threshold_type="fixed",
            min_word_threshold=5,
        )
        run_kwargs["markdown_generator"] = DefaultMarkdownGenerator(
            content_filter=content_filter
        )

    if mode == "focused":
        run_kwargs["css_selector"] = (
            "main, article, [role='main'], #content, "
            ".post-content, .entry-content, .markdown-section, .documentation, "
            ".docs-content, .content, #terminal-mkdocs-main-content, .md-content"
        )
        run_kwargs["excluded_selector"] = (
            "nav, footer, header, .sidebar, .menu, .ad, "
            ".cookie-banner, .social-share, .md-sidebar, .md-header"
        )

    run_cfg = CrawlerRunConfig(**run_kwargs)

    async with AsyncWebCrawler(config=browser_cfg) as crawler:
        try:
            result = await crawler.arun(url=url, config=run_cfg)

            if not result.success:
                if DEBUG:
                    print(f"[Sensor] Pass '{mode}' failed: {result.error_message}")
                return "", []

            markdown = result.markdown or ""

            # Extract image metadata from media dict
            images = []
            if result.media and isinstance(result.media, dict):
                images = result.media.get("images", [])

            if DEBUG:
                html_len = len(result.html or "")
                print(f"[Sensor] Pass '{mode}': HTML={html_len}, "
                      f"MD={len(markdown)}, Images={len(images)}")

            return markdown, images
        except Exception as e:
            if DEBUG:
                print(f"[Sensor] Pass '{mode}' exception: {e}")
            return "", []


async def scrape_url(url: str, *, force: bool = False) -> ScrapeResult:
    """
    Scrape a URL and save high-fidelity Markdown.

    Returns a ScrapeResult with the markdown path, image list, and stats.
    """
    slug = _slug(url)
    md_path = DATA_DIR / f"{slug}.md"

    if md_path.exists() and not force:
        if DEBUG:
            print(f"[Sensor] Cache hit: {md_path.name}")
        return ScrapeResult(md_path=md_path, cached=True)

    if DEBUG:
        print(f"[Sensor] Scraping: {url}")

    all_images = []

    # Pass 1: High Fidelity
    markdown, images = await _crawl_once(url, mode="focused")
    all_images.extend(images)
    word_count = len(markdown.split())

    # Pass 2: Balanced
    if word_count < MIN_WORD_THRESHOLD:
        if DEBUG:
            print(f"[Sensor] Pass 1 yielded {word_count} words. Trying Pass 2...")
        markdown, images = await _crawl_once(url, mode="balanced")
        if not all_images:
            all_images.extend(images)
        word_count = len(markdown.split())

    # Pass 3: Safe Mode
    if word_count < MIN_WORD_THRESHOLD:
        if DEBUG:
            print(f"[Sensor] Pass 2 yielded {word_count} words. Trying Pass 3 (Safe)...")
        markdown, images = await _crawl_once(url, mode="safe")
        if not all_images:
            all_images.extend(images)
        word_count = len(markdown.split())

    if not markdown or word_count < 5:
        raise RuntimeError(
            f"Could not extract meaningful content from {url}. (All 3 passes failed)"
        )

    # Save markdown
    header = (
        f"<!-- Sitekick Scrape -->\n"
        f"<!-- URL: {url} -->\n"
        f"<!-- Date: {datetime.now(timezone.utc).isoformat()} -->\n"
        f"<!-- Images: {len(all_images)} -->\n\n"
    )
    md_path.write_text(header + markdown, encoding="utf-8")

    if DEBUG:
        print(f"[Sensor] ✓ Saved {word_count:,} words + "
              f"{len(all_images)} image refs → {md_path.name}")

    return ScrapeResult(
        md_path=md_path,
        images=all_images,
        word_count=word_count,
        cached=False,
    )


def scrape_url_sync(url: str, *, force: bool = False) -> ScrapeResult:
    """Synchronous wrapper for scrape_url."""
    loop = asyncio.new_event_loop()
    try:
        return loop.run_until_complete(scrape_url(url, force=force))
    finally:
        loop.close()


if __name__ == "__main__":
    import sys as _sys
    if len(_sys.argv) < 2:
        print("Usage: python -m src.scraper <URL>")
        _sys.exit(1)
    target = _sys.argv[1]
    result = asyncio.run(scrape_url(target, force=True))
    print(f"Done → {result.md_path} ({result.word_count} words, "
          f"{len(result.images)} images)")

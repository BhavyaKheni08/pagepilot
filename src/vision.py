"""
Phase 3 — The Eye  (src/vision.py)
──────────────────────────────────
Multimodal Vision Worker using Llama 3.2-Vision via Ollama.

Converts images found on scraped pages into rich text transcriptions,
which are then vectorized and stored alongside text chunks.

Usage:
    from src.vision import transcribe_image, transcribe_images_batch
    text = transcribe_image("https://example.com/chart.png")
"""

import base64
import hashlib
import re
import sys
import os
import time
from io import BytesIO
from pathlib import Path
from typing import Optional
from urllib.parse import urljoin, urlparse

import httpx

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from pagepilot_config import (
    DATA_DIR,
    DEBUG,
    OLLAMA_BASE_URL,
    VISION_ENABLED,
    VISION_MODEL,
)


# ── High-Intensity Vision Prompt ────────────────────────────
VISION_SYSTEM_PROMPT = """\
Analyze this image as if you are a data entry expert. \
Your goal is to convert visual information into a comprehensive text document.

OCR: Transcribe all text exactly as it appears.

Tables: If a table exists, recreate it in Markdown format.

Data Points: If a chart or graph exists, list the X and Y axis values \
and the primary trends.

Visual Context: Describe the layout, branding, mood, and primary objects.

Instruction: Provide only the transcription and description. \
Do not say 'Here is the analysis.' Go straight to the data.\
"""


# ── Image filtering ─────────────────────────────────────────
# Skip common decorative/tracking images
SKIP_PATTERNS = [
    r"badge",
    r"shield",
    r"icon",
    r"logo",
    r"avatar",
    r"favicon",
    r"pixel",
    r"tracking",
    r"spacer",
    r"\.svg",
    r"1x1",
    r"loading",
    r"spinner",
    r"emoji",
    r"trendshift\.io/api/badge",
    r"img\.shields\.io",
    r"badge\.fury\.io",
    r"static\.pepy\.tech/badge",
    r"github\.com.*?/badge",
]
SKIP_RE = re.compile("|".join(SKIP_PATTERNS), re.IGNORECASE)

# Minimum pixel width to consider meaningful
MIN_IMAGE_WIDTH = 100

# Maximum images to process per page (safety valve)
MAX_IMAGES_PER_PAGE = 15


def _is_meaningful_image(img_data: dict) -> bool:
    """
    Filter out decorative badges, icons, and tracking pixels.
    Only keep content-rich images worth transcribing.
    """
    src = img_data.get("src", "")
    alt = img_data.get("alt", "")
    width = img_data.get("width", 0)

    # Skip known badge/icon patterns
    if SKIP_RE.search(src) or SKIP_RE.search(alt):
        return False

    # Skip tiny images (likely icons or spacers)
    if width and isinstance(width, (int, float)) and width < MIN_IMAGE_WIDTH:
        return False

    # Skip data URIs that are tiny (base64 icons)
    if src.startswith("data:") and len(src) < 500:
        return False

    return True


def _resolve_url(src: str, page_url: str) -> str:
    """Resolve a potentially relative image URL to absolute."""
    if src.startswith("data:"):
        return src  # Already embedded
    if src.startswith("//"):
        return "https:" + src
    if src.startswith("/") or not src.startswith("http"):
        return urljoin(page_url, src)
    return src


def _download_image_as_base64(url: str, *, timeout: float = 15.0) -> Optional[str]:
    """Download an image and return it as a base64-encoded string."""
    try:
        with httpx.Client(timeout=timeout, follow_redirects=True) as client:
            resp = client.get(url)
            resp.raise_for_status()

            content_type = resp.headers.get("content-type", "")
            if not content_type.startswith("image/"):
                if DEBUG:
                    print(f"[Eye] Skipping non-image content-type: {content_type}")
                return None

            b64 = base64.b64encode(resp.content).decode("utf-8")

            # Skip if the image data is too small (likely a pixel/icon)
            if len(resp.content) < 1000:
                if DEBUG:
                    print(f"[Eye] Skipping tiny image ({len(resp.content)} bytes)")
                return None

            return b64
    except Exception as e:
        if DEBUG:
            print(f"[Eye] Failed to download {url[:80]}: {e}")
        return None


def transcribe_image(
    image_source: str,
    page_url: str = "",
    *,
    alt_text: str = "",
) -> Optional[dict]:
    """
    Transcribe a single image using Llama 3.2-Vision via Ollama.

    Parameters
    ----------
    image_source : str
        URL of the image to transcribe.
    page_url : str
        The parent page where this image was found.
    alt_text : str
        Alt text from the HTML (used as context hint).

    Returns
    -------
    dict or None
        {
            "transcription": str,
            "source_url": image_source,
            "page_url": page_url,
            "alt_text": alt_text,
        }
    """
    if not VISION_ENABLED:
        return None

    import ollama

    # Download and encode
    if image_source.startswith("data:"):
        # Extract base64 from data URI
        try:
            b64_data = image_source.split(",", 1)[1]
        except IndexError:
            return None
    else:
        b64_data = _download_image_as_base64(image_source)
        if not b64_data:
            return None

    if DEBUG:
        print(f"[Eye] Transcribing: {image_source[:80]}...")

    try:
        response = ollama.chat(
            model=VISION_MODEL,
            messages=[
                {
                    "role": "user",
                    "content": VISION_SYSTEM_PROMPT,
                    "images": [b64_data],
                }
            ],
            options={"temperature": 0.1},  # Very factual
        )

        transcription = response["message"]["content"].strip()

        if not transcription or len(transcription) < 10:
            if DEBUG:
                print("[Eye] Transcription too short, skipping.")
            return None

        if DEBUG:
            print(f"[Eye] ✓ Transcription: {len(transcription)} chars")

        return {
            "transcription": transcription,
            "source_url": image_source,
            "page_url": page_url,
            "alt_text": alt_text,
        }
    except Exception as e:
        if DEBUG:
            print(f"[Eye] Vision model error: {e}")
        return None


def extract_and_transcribe(
    images: list[dict],
    page_url: str,
) -> list[dict]:
    """
    Process a batch of image metadata dicts from Crawl4AI.

    Parameters
    ----------
    images : list[dict]
        Image dicts from CrawlResult.media['images'],
        each with keys: src, alt, score, width, etc.
    page_url : str
        The parent page URL.

    Returns
    -------
    list[dict]
        List of successful transcription results.
    """
    if not VISION_ENABLED or not images:
        return []

    # Filter to meaningful images only
    meaningful = [img for img in images if _is_meaningful_image(img)]

    if DEBUG:
        print(f"[Eye] {len(images)} images found, {len(meaningful)} are meaningful")

    # Cap the number of images
    meaningful = meaningful[:MAX_IMAGES_PER_PAGE]

    results = []
    for i, img in enumerate(meaningful):
        src = _resolve_url(img.get("src", ""), page_url)
        alt = img.get("alt", "")

        if DEBUG:
            print(f"[Eye] Processing image {i+1}/{len(meaningful)}: {src[:60]}...")

        result = transcribe_image(src, page_url, alt_text=alt)
        if result:
            results.append(result)

    if DEBUG:
        print(f"[Eye] ✓ Transcribed {len(results)}/{len(meaningful)} images")

    return results


# ── CLI entry-point ─────────────────────────────────────────
if __name__ == "__main__":
    import sys as _sys

    if len(_sys.argv) < 2:
        print("Usage: python -m src.vision <image_url>")
        _sys.exit(1)

    url = _sys.argv[1]
    result = transcribe_image(url, page_url="cli-test")
    if result:
        print(f"\n{'─' * 60}")
        print(result["transcription"])
    else:
        print("Transcription failed.")

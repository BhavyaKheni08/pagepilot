"""
The Hybrid PDF Engine  (src/pdf_processor.py)
──────────────────────────────────────────────
Three-stream PDF intelligence pipeline:

Stream A: Searchable Text Layer  (PyMuPDF — 100% precision OCR)
Stream B: Page-Level Visual Layer (pdf2image + Vision — layout understanding)
Stream C: Surgical Image-Object Layer (PyMuPDF extract — deep dive)

Produces "Knowledge Bricks" per page:
    [RAW TEXT] + [PAGE VISUAL SUMMARY] + [SURGICAL IMAGE DESCRIPTIONS]

Usage:
    from src.pdf_processor import process_pdf
    result = process_pdf(Path("document.pdf"))
"""

import asyncio
import base64
import hashlib
import shutil
import sys
import os
import tempfile
from dataclasses import dataclass, field
from io import BytesIO
from pathlib import Path
from typing import Optional

import fitz  # PyMuPDF

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from pagepilot_config import (
    DATA_DIR,
    DEBUG,
    OLLAMA_BASE_URL,
    PDF_DPI,
    TEMP_DIR,
    VISION_ENABLED,
    VISION_MODEL,
)


# ── Vision Prompts (specialised for PDF) ────────────────────

PAGE_ANALYSIS_PROMPT = """\
You are analyzing a rendered PDF page image. Summarize the layout and visual \
flow of this page. Focus on:

1. STRUCTURE: Describe the layout (single column, multi-column, header/footer).
2. KEY ELEMENTS: Identify tables, charts, diagrams, or images present.
3. TEXT FLOW: Note how text blocks relate to surrounding visuals.
4. IMPORTANT DATA: If you see any numbers, labels, or key terms, transcribe them.

Instruction: Go straight to the description. Do not say 'Here is the analysis.'\
"""

OBJECT_ANALYSIS_PROMPT = """\
Analyze this extracted image from a PDF document. Your goal is to convert \
every piece of visual information into text:

OCR: Transcribe all text exactly as it appears.
Tables: If a table exists, recreate it in Markdown format with proper alignment.
Charts/Graphs: List all axis labels, data points, legends and primary trends.
Diagrams: Describe the flow, connections, and labels step-by-step.
Photos: Describe the contents, context, and any visible text.

Instruction: Provide only the transcription and description. \
Do not say 'Here is the analysis.' Go straight to the data.\
"""


# ── Data Types ──────────────────────────────────────────────

@dataclass
class ExtractedImage:
    """An image extracted from a PDF page."""
    page_no: int
    image_index: int
    image_bytes: bytes
    width: int
    height: int
    ext: str  # png, jpeg, etc.

    @property
    def b64(self) -> str:
        return base64.b64encode(self.image_bytes).decode("utf-8")

    @property
    def size_kb(self) -> float:
        return len(self.image_bytes) / 1024


@dataclass
class PageBrick:
    """A Knowledge Brick for one PDF page."""
    page_no: int
    raw_text: str = ""
    page_visual_summary: str = ""
    surgical_descriptions: list[str] = field(default_factory=list)
    num_images: int = 0
    has_visuals: bool = False

    @property
    def combined_content(self) -> str:
        """Build the unified Knowledge Brick text block."""
        parts = []

        if self.raw_text.strip():
            parts.append(f"[Page {self.page_no} — Raw Text]\n{self.raw_text.strip()}")

        if self.page_visual_summary.strip():
            parts.append(
                f"[Page {self.page_no} — Visual Layout Summary]\n"
                f"{self.page_visual_summary.strip()}"
            )

        for i, desc in enumerate(self.surgical_descriptions):
            if desc.strip():
                parts.append(
                    f"[Page {self.page_no} — Image {i+1} Analysis]\n{desc.strip()}"
                )

        return "\n\n".join(parts)


@dataclass
class PDFResult:
    """Complete result from processing a PDF."""
    filename: str
    total_pages: int
    bricks: list[PageBrick] = field(default_factory=list)
    total_images: int = 0
    pages_with_visuals: int = 0

    @property
    def all_content(self) -> str:
        """All Knowledge Bricks as one document."""
        return "\n\n---\n\n".join(
            brick.combined_content for brick in self.bricks
            if brick.combined_content.strip()
        )


# ── Stream A: Searchable Text Extraction ────────────────────

def _extract_text_per_page(doc: fitz.Document) -> dict[int, str]:
    """
    Extract raw text from every page using PyMuPDF.
    Returns {page_no: text} (1-indexed).
    """
    texts = {}
    for page_num in range(len(doc)):
        page = doc[page_num]
        text = page.get_text("text")
        texts[page_num + 1] = text
        if DEBUG:
            words = len(text.split())
            print(f"[PDF·A] Page {page_num + 1}: {words} words extracted")
    return texts


# ── Stream C: Surgical Image-Object Extraction ─────────────

def _extract_images(doc: fitz.Document) -> list[ExtractedImage]:
    """
    Extract raw image objects directly from the PDF binary.
    Filters out tiny decorative images (< 5KB or < 50px).
    """
    images = []
    for page_num in range(len(doc)):
        page = doc[page_num]
        image_list = page.get_images(full=True)

        for img_idx, img_info in enumerate(image_list):
            xref = img_info[0]
            try:
                base_image = doc.extract_image(xref)
                if not base_image:
                    continue

                img_bytes = base_image["image"]
                width = base_image.get("width", 0)
                height = base_image.get("height", 0)
                ext = base_image.get("ext", "png")

                # Skip tiny images (icons, bullets, etc.)
                if len(img_bytes) < 5000:
                    continue
                if width < 50 or height < 50:
                    continue

                images.append(ExtractedImage(
                    page_no=page_num + 1,
                    image_index=img_idx,
                    image_bytes=img_bytes,
                    width=width,
                    height=height,
                    ext=ext,
                ))
            except Exception as e:
                if DEBUG:
                    print(f"[PDF·C] Failed to extract image {xref} "
                          f"from page {page_num + 1}: {e}")

    if DEBUG:
        print(f"[PDF·C] Extracted {len(images)} meaningful images")
    return images


# ── Stream B: Page-Level Visual Rendering ───────────────────

def _render_pages_as_images(pdf_path: Path) -> list[tuple[int, str]]:
    """
    Render each PDF page as a 300 DPI PNG and return as base64.
    Returns [(page_no, base64_string), ...] (1-indexed).
    """
    from pdf2image import convert_from_path

    try:
        pil_images = convert_from_path(str(pdf_path), dpi=PDF_DPI)
    except Exception as e:
        if DEBUG:
            print(f"[PDF·B] pdf2image failed: {e}")
        return []

    results = []
    for i, img in enumerate(pil_images):
        buf = BytesIO()
        img.save(buf, format="PNG")
        b64 = base64.b64encode(buf.getvalue()).decode("utf-8")
        results.append((i + 1, b64))

    if DEBUG:
        print(f"[PDF·B] Rendered {len(results)} pages at {PDF_DPI} DPI")
    return results


# ── Vision Worker (throttled) ───────────────────────────────

def _vision_analyze(b64_image: str, prompt: str) -> str:
    """
    Send an image to Llama 3.2-Vision with the given prompt.
    Synchronous — designed to be called within the throttled semaphore.
    """
    if not VISION_ENABLED:
        return ""

    import ollama

    try:
        response = ollama.chat(
            model=VISION_MODEL,
            messages=[{
                "role": "user",
                "content": prompt,
                "images": [b64_image],
            }],
            options={"temperature": 0.1},
        )
        result = response["message"]["content"].strip()
        return result if len(result) > 10 else ""
    except Exception as e:
        if DEBUG:
            print(f"[PDF·V] Vision error: {e}")
        return ""


# ── Main Pipeline ───────────────────────────────────────────

def process_pdf(
    pdf_path: Path,
    *,
    enable_page_vision: bool = True,
    enable_surgical_vision: bool = True,
    max_vision_pages: int = 30,
    progress_callback=None,
) -> PDFResult:
    """
    Process a PDF through the three-stream pipeline.

    Parameters
    ----------
    pdf_path : Path
        Path to the PDF file.
    enable_page_vision : bool
        Whether to run Stream B (page-level rendering + Vision).
    enable_surgical_vision : bool
        Whether to run Stream C (extracted image + Vision).
    max_vision_pages : int
        Max pages to send through the vision model (resource management).
    progress_callback : callable, optional
        Called with (step_name: str, current: int, total: int) for UI updates.

    Returns
    -------
    PDFResult
        Complete processing result with Knowledge Bricks.
    """
    filename = pdf_path.name

    if DEBUG:
        print(f"[PDF] Opening: {filename}")

    doc = fitz.open(str(pdf_path))
    total_pages = len(doc)

    if DEBUG:
        print(f"[PDF] {total_pages} pages detected")

    # ── Stream A: Text Extraction (always runs) ─────────────
    if progress_callback:
        progress_callback("Extracting text", 0, total_pages)

    page_texts = _extract_text_per_page(doc)

    # ── Stream C: Surgical Image Extraction (always runs) ───
    if progress_callback:
        progress_callback("Extracting images", 0, total_pages)

    extracted_images = _extract_images(doc)

    # Group images by page
    images_by_page: dict[int, list[ExtractedImage]] = {}
    for img in extracted_images:
        images_by_page.setdefault(img.page_no, []).append(img)

    # ── Stream B: Page Rendering (if enabled) ───────────────
    rendered_pages: dict[int, str] = {}
    if enable_page_vision and VISION_ENABLED:
        if progress_callback:
            progress_callback("Rendering pages", 0, total_pages)

        page_renders = _render_pages_as_images(pdf_path)
        for page_no, b64 in page_renders:
            if page_no <= max_vision_pages:
                rendered_pages[page_no] = b64

    doc.close()

    # ── Build Knowledge Bricks ──────────────────────────────
    bricks = []
    total_images_analyzed = 0

    for page_no in range(1, total_pages + 1):
        if progress_callback:
            progress_callback("Building Knowledge Bricks", page_no, total_pages)

        brick = PageBrick(page_no=page_no)

        # Stream A result
        brick.raw_text = page_texts.get(page_no, "")

        # Stream B: Page-level vision analysis
        if page_no in rendered_pages and enable_page_vision:
            if DEBUG:
                print(f"[PDF·B] Analyzing page {page_no} layout...")
            brick.page_visual_summary = _vision_analyze(
                rendered_pages[page_no], PAGE_ANALYSIS_PROMPT
            )

        # Stream C: Surgical image analysis
        page_images = images_by_page.get(page_no, [])
        brick.num_images = len(page_images)

        if page_images and enable_surgical_vision and VISION_ENABLED:
            for img in page_images[:5]:  # Max 5 images per page
                if DEBUG:
                    print(f"[PDF·C] Analyzing image {img.image_index} "
                          f"on page {page_no} "
                          f"({img.width}x{img.height}, {img.size_kb:.0f}KB)...")
                desc = _vision_analyze(img.b64, OBJECT_ANALYSIS_PROMPT)
                if desc:
                    brick.surgical_descriptions.append(desc)
                    total_images_analyzed += 1

        brick.has_visuals = bool(
            brick.page_visual_summary or brick.surgical_descriptions
        )
        bricks.append(brick)

    pages_with_visuals = sum(1 for b in bricks if b.has_visuals)

    if DEBUG:
        print(f"[PDF] ✓ Complete: {total_pages} pages, "
              f"{total_images_analyzed} images analyzed, "
              f"{pages_with_visuals} pages with visual data")

    return PDFResult(
        filename=filename,
        total_pages=total_pages,
        bricks=bricks,
        total_images=len(extracted_images),
        pages_with_visuals=pages_with_visuals,
    )


# ── CLI entry-point ─────────────────────────────────────────
if __name__ == "__main__":
    import sys as _sys

    if len(_sys.argv) < 2:
        print("Usage: python -m src.pdf_processor <pdf_file>")
        _sys.exit(1)

    pdf = Path(_sys.argv[1])
    if not pdf.exists():
        print(f"File not found: {pdf}")
        _sys.exit(1)

    result = process_pdf(pdf)
    print(f"\n{'═' * 60}")
    print(f"PDF: {result.filename}")
    print(f"Pages: {result.total_pages}")
    print(f"Images: {result.total_images}")
    print(f"Pages with visuals: {result.pages_with_visuals}")
    print(f"{'═' * 60}")

    for brick in result.bricks[:3]:  # Show first 3 pages
        print(f"\n{'─' * 40}")
        print(brick.combined_content[:500])

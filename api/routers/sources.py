"""Sources router: GET /sources (list), POST /sources (create = scrape + ingest)."""

import asyncio
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

router = APIRouter()


class CreateSourceBody(BaseModel):
    url: str | None = None
    force: bool = False


def _run_scrape_and_ingest(url: str, force: bool) -> dict:
    """Synchronous scrape + ingest (and optional vision). Run in thread."""
    from src.scraper import scrape_url
    from src.ingester import ingest_document, ingest_visual_data
    from sitekick_config import VISION_ENABLED

    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    try:
        scrape_result = loop.run_until_complete(scrape_url(url.strip(), force=force))
    finally:
        loop.close()

    stats = ingest_document(
        scrape_result.md_path, 
        url.strip(), 
        force=force, 
        word_count=getattr(scrape_result, "word_count", 0)
    )
    visual_chunks = 0
    if scrape_result.images and not scrape_result.cached and VISION_ENABLED:
        try:
            from src.vision import extract_and_transcribe
            transcriptions = extract_and_transcribe(scrape_result.images, url.strip())
            v_stats = ingest_visual_data(transcriptions, url.strip(), force=force)
            visual_chunks = v_stats.get("visual_chunks", 0)
        except Exception:
            pass
    return {
        "source_url": url.strip(),
        "chunks": stats["chunks"],
        "visual_chunks": visual_chunks,
        "word_count": getattr(scrape_result, "word_count", 0),
    }


@router.get("")
async def list_sources():
    """List known sources and stats."""
    from src.ingester import list_sources as do_list
    return do_list()


@router.post("")
async def create_source(body: CreateSourceBody):
    """Create a source by scraping and ingesting a URL."""
    if not body.url or not body.url.strip():
        raise HTTPException(status_code=400, detail="url is required")
    url = body.url.strip()
    if not url.startswith(("http://", "https://")):
        url = "https://" + url
    try:
        result = await asyncio.to_thread(_run_scrape_and_ingest, url, body.force)
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

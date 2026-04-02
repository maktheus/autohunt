"""
/api/v1/scraper — trigger and status for registered scraper plugins.
"""
import asyncio
import logging
import uuid

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from autohunt.services.scheduler import get_scraper_status, trigger_scraper
from autohunt.services.scrapers.registry import registry

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/scraper", tags=["Scraper"])

_running: set[str] = set()


class TriggerRequest(BaseModel):
    source: str
    keyword: str = "python backend"
    location: str = ""


@router.post("/trigger", status_code=202)
async def trigger(body: TriggerRequest):
    if body.source not in registry.list_sources():
        known = ", ".join(registry.list_sources())
        raise HTTPException(400, detail={
            "detail": f"Unknown source '{body.source}'. Registered: {known}",
            "code": "UNKNOWN_SOURCE",
        })

    if body.source in _running:
        raise HTTPException(409, detail={
            "detail": f"Scraper '{body.source}' already running",
            "code": "SCRAPER_RUNNING",
        })

    run_id = str(uuid.uuid4())
    _running.add(body.source)

    async def _run():
        try:
            await trigger_scraper(body.source, body.keyword, body.location)
        finally:
            _running.discard(body.source)

    asyncio.create_task(_run())
    return {"run_id": run_id, "status": "running", "source": body.source}


@router.get("/status")
def status():
    return {"scrapers": get_scraper_status()}

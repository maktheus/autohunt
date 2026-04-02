"""
APScheduler-based periodic scraper scheduler.
Scrapers are registered with the SourceRegistry and run every N hours.
"""
import asyncio
import logging
from datetime import datetime

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from sqlmodel import Session, select

from autohunt.config import settings
from autohunt.database import engine
from autohunt.models.job import Job
from autohunt.services.scrapers.registry import registry

logger = logging.getLogger(__name__)

scheduler = AsyncIOScheduler()

# Track last run metadata per source
_scraper_state: dict[str, dict] = {}


async def _run_scraper(source_id: str, keyword: str = "python backend", location: str = "") -> dict:
    """Run a single scraper and persist results to DB."""
    state = {
        "last_run": datetime.utcnow().isoformat(),
        "last_run_status": "ok",
        "jobs_found_last_run": 0,
        "health": "ok",
        "error_detail": None,
    }
    try:
        plugin = registry.get(source_id)
        jobs_raw = await plugin.search(keyword=keyword, location=location)

        with Session(engine) as session:
            new_count = 0
            for raw in jobs_raw:
                # Deduplicate by URL
                existing = session.exec(select(Job).where(Job.url == raw.url)).first()
                if existing:
                    continue
                job = Job(
                    title=raw.title,
                    company=raw.company,
                    source=raw.source or source_id,
                    url=raw.url,
                    description=raw.description,
                    remote=raw.remote,
                    location=raw.location,
                    salary_raw=raw.salary_raw,
                    seniority=raw.seniority,
                )
                session.add(job)
                new_count += 1
            session.commit()
            state["jobs_found_last_run"] = new_count
            logger.info("[%s] Scraper done: %d new jobs", source_id, new_count)

    except KeyError as e:
        logger.error("Scraper not found: %s", e)
        state.update(last_run_status="error", health="error", error_detail=str(e))
    except Exception as e:
        logger.error("[%s] Scraper error: %s", source_id, e)
        state.update(last_run_status="error", health="error", error_detail=str(e))

    _scraper_state[source_id] = state
    return state


async def trigger_scraper(source_id: str, keyword: str, location: str = "") -> dict:
    """Manually trigger a scraper run. Called by the /scraper/trigger endpoint."""
    return await _run_scraper(source_id, keyword, location)


def get_scraper_status() -> list[dict]:
    """Return health/status of all registered scrapers."""
    statuses = []
    for source_id in registry.list_sources():
        plugin = registry.get(source_id)
        state = _scraper_state.get(source_id, {
            "last_run": None,
            "last_run_status": "never_run",
            "jobs_found_last_run": 0,
            "health": "ok",
            "error_detail": None,
        })
        statuses.append({
            "source": source_id,
            "display_name": plugin.display_name,
            **state,
        })
    return statuses


def start_scheduler(keyword: str = "python backend") -> None:
    """Register periodic jobs and start the scheduler."""
    for source_id in registry.list_sources():
        scheduler.add_job(
            _run_scraper,
            "interval",
            hours=settings.scraper_interval_hours,
            args=[source_id, keyword],
            id=f"scraper_{source_id}",
            replace_existing=True,
        )
        logger.info("Scheduled scraper '%s' every %dh", source_id, settings.scraper_interval_hours)

    scheduler.start()
    logger.info("Scheduler started")

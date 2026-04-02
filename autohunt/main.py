"""
AutoHunt FastAPI Application Entry Point
"""
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from autohunt.config import settings
from autohunt.database import create_db_and_tables
from autohunt.routers import applications, config, jobs, prefill, scraper
from autohunt.services.scrapers.gupy import GupyScraper
from autohunt.services.scrapers.linkedin import LinkedInScraper
from autohunt.services.scrapers.registry import registry
from autohunt.services.scheduler import start_scheduler

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # --- Startup ---
    logger.info("Starting %s v%s", settings.app_name, settings.app_version)
    create_db_and_tables()

    # Register scraper plugins
    registry.register(GupyScraper())
    registry.register(LinkedInScraper())
    # To add more: registry.register(GreenhouseScraper())

    # Start periodic scheduler
    start_scheduler(keyword="python backend")
    logger.info("AutoHunt backend ready")
    yield
    # --- Shutdown ---
    logger.info("Shutting down AutoHunt")


app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description=(
        "Job hunting automation API with local LLM CV adaptation, "
        "pre-fill review flow, and full application audit trail."
    ),
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

PREFIX = settings.api_prefix
app.include_router(jobs.router, prefix=PREFIX)
app.include_router(prefill.router, prefix=PREFIX)
app.include_router(applications.router, prefix=PREFIX)
app.include_router(scraper.router, prefix=PREFIX)
app.include_router(config.router, prefix=PREFIX)


@app.get("/health")
def health():
    return {"status": "ok", "version": settings.app_version}

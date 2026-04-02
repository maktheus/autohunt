"""
GupyScraper — scrapes public Gupy job portals.
Uses Playwright in headless mode to handle JS-rendered pages.
"""
import asyncio
import logging
from typing import Any

from playwright.async_api import async_playwright

from autohunt.services.scrapers.base import FillResult, JobRaw

logger = logging.getLogger(__name__)

# Common Gupy portal base URL pattern
GUPY_SEARCH_URL = "https://portal.gupy.io/job-search/term={keyword}"


class GupyScraper:
    source_id = "gupy"
    display_name = "Gupy"

    async def search(self, keyword: str, location: str = "") -> list[JobRaw]:
        jobs: list[JobRaw] = []
        url = GUPY_SEARCH_URL.format(keyword=keyword.replace(" ", "%20"))

        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            page = await browser.new_page()
            try:
                await page.goto(url, timeout=30000)
                await page.wait_for_selector("[data-testid='job-card']", timeout=15000)

                cards = await page.query_selector_all("[data-testid='job-card']")
                for card in cards[:30]:  # cap at 30 per run
                    try:
                        title_el = await card.query_selector("h3")
                        company_el = await card.query_selector("[data-testid='job-card-company']")
                        link_el = await card.query_selector("a")
                        remote_el = await card.query_selector("[data-testid='job-card-workplace-type']")

                        title = (await title_el.inner_text()).strip() if title_el else ""
                        company = (await company_el.inner_text()).strip() if company_el else ""
                        href = await link_el.get_attribute("href") if link_el else ""
                        remote_text = (await remote_el.inner_text()).strip().lower() if remote_el else ""

                        if not title or not href:
                            continue

                        full_url = href if href.startswith("http") else f"https://portal.gupy.io{href}"
                        jobs.append(JobRaw(
                            title=title,
                            company=company,
                            url=full_url,
                            remote="remoto" in remote_text or "remote" in remote_text,
                            location=location,
                            source=self.source_id,
                        ))
                    except Exception as e:
                        logger.warning("Error parsing Gupy card: %s", e)
            except Exception as e:
                logger.error("GupyScraper.search failed: %s", e)
            finally:
                await browser.close()

        # Fetch descriptions in parallel (max 5 concurrent)
        sem = asyncio.Semaphore(5)
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            tasks = [self._fetch_description(browser, sem, job) for job in jobs]
            jobs = await asyncio.gather(*tasks)
            await browser.close()

        return [j for j in jobs if j.description]

    async def _fetch_description(self, browser, sem, job: JobRaw) -> JobRaw:
        async with sem:
            try:
                page = await browser.new_page()
                await page.goto(job.url, timeout=20000)
                desc_el = await page.query_selector("[data-testid='job-description']")
                if desc_el:
                    job.description = (await desc_el.inner_text()).strip()
                await page.close()
            except Exception as e:
                logger.warning("Failed to fetch description for %s: %s", job.url, e)
        return job

    async def inspect_form(self, url: str) -> dict[str, Any]:
        """
        Opens the application page and detects input fields.
        Returns: { "field_name": "label_text" }
        """
        fields: dict[str, Any] = {}
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            page = await browser.new_page()
            try:
                await page.goto(url, timeout=30000)
                # Click "Apply" button if present
                apply_btn = page.get_by_role("button", name="Candidatar")
                if await apply_btn.count():
                    await apply_btn.first.click()
                    await page.wait_for_timeout(2000)

                inputs = await page.query_selector_all("input:not([type=hidden]), textarea, select")
                for inp in inputs:
                    name = await inp.get_attribute("name") or await inp.get_attribute("id") or ""
                    placeholder = await inp.get_attribute("placeholder") or ""
                    label = name or placeholder
                    if label:
                        fields[label] = ""
            except Exception as e:
                logger.error("GupyScraper.inspect_form failed: %s", e)
            finally:
                await browser.close()
        return fields

    async def fill_form(self, url: str, fields: dict[str, Any]) -> FillResult:
        """
        Fills form fields in HEADED browser — user clicks Submit manually.
        """
        filled: dict[str, Any] = {}
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=False, slow_mo=200)
            page = await browser.new_page()
            try:
                await page.goto(url, timeout=30000)
                apply_btn = page.get_by_role("button", name="Candidatar")
                if await apply_btn.count():
                    await apply_btn.first.click()
                    await page.wait_for_timeout(2000)

                for field_name, value in fields.items():
                    if not value:
                        continue
                    try:
                        locator = page.locator(
                            f"input[name='{field_name}'], input[id='{field_name}'], "
                            f"textarea[name='{field_name}'], textarea[id='{field_name}']"
                        )
                        if await locator.count():
                            await locator.first.fill(str(value))
                            filled[field_name] = value
                    except Exception as e:
                        logger.warning("Could not fill field '%s': %s", field_name, e)

                # Leave browser open for manual submit
                logger.info("Form filled. Waiting for manual submit...")
                await page.wait_for_timeout(300_000)  # 5 min timeout
            except Exception as e:
                logger.error("GupyScraper.fill_form failed: %s", e)
                return FillResult(success=False, error_step="fill_form", error_detail=str(e))
            finally:
                await browser.close()

        return FillResult(success=True, fields_filled=filled)

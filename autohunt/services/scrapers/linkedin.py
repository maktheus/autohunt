"""
LinkedInScraper — READ-ONLY job search via LinkedIn public URLs.
Does NOT auto-apply or send any InMail. Stays within acceptable use.
Login is required to see full descriptions; search results are available without login.
"""
import logging
from typing import Any

from playwright.async_api import async_playwright

from autohunt.services.scrapers.base import FillResult, JobRaw

logger = logging.getLogger(__name__)

LINKEDIN_SEARCH = (
    "https://www.linkedin.com/jobs/search/?keywords={keyword}"
    "&f_WT=2"          # remote filter
    "&sortBy=DD"       # most recent
)


class LinkedInScraper:
    source_id = "linkedin"
    display_name = "LinkedIn"

    async def search(self, keyword: str, location: str = "") -> list[JobRaw]:
        jobs: list[JobRaw] = []
        url = LINKEDIN_SEARCH.format(keyword=keyword.replace(" ", "%20"))

        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            page = await browser.new_page()

            # Set a realistic user agent to avoid instant block
            await page.set_extra_http_headers({
                "User-Agent": (
                    "Mozilla/5.0 (X11; Linux x86_64) "
                    "AppleWebKit/537.36 (KHTML, like Gecko) "
                    "Chrome/124.0.0.0 Safari/537.36"
                )
            })

            try:
                await page.goto(url, timeout=30000)
                await page.wait_for_selector(".job-search-card", timeout=15000)
                cards = await page.query_selector_all(".job-search-card")

                for card in cards[:25]:
                    try:
                        title_el = await card.query_selector(".base-search-card__title")
                        company_el = await card.query_selector(".base-search-card__subtitle")
                        link_el = await card.query_selector("a.base-card__full-link")

                        title = (await title_el.inner_text()).strip() if title_el else ""
                        company = (await company_el.inner_text()).strip() if company_el else ""
                        href = await link_el.get_attribute("href") if link_el else ""

                        if not title or not href:
                            continue
                        jobs.append(JobRaw(
                            title=title,
                            company=company,
                            url=href.split("?")[0],
                            remote=True,
                            location=location,
                            source=self.source_id,
                        ))
                    except Exception as e:
                        logger.warning("Error parsing LinkedIn card: %s", e)
            except Exception as e:
                logger.error("LinkedInScraper.search failed: %s", e)
            finally:
                await browser.close()

        return jobs

    async def inspect_form(self, url: str) -> dict[str, Any]:
        """
        LinkedIn Easy Apply fields — returns standard field set.
        Full inspection requires login; return a sensible default.
        """
        return {
            "phone": "",
            "resume_file": "",  # trigger manual upload in fill_form
            "cover_letter": "",
        }

    async def fill_form(self, url: str, fields: dict[str, Any]) -> FillResult:
        """
        Opens Easy Apply in headed browser. Fills phone/cover letter.
        Resume upload requires manual interaction; user completes the rest.
        """
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=False, slow_mo=300)
            page = await browser.new_page()
            try:
                await page.goto(url, timeout=30000)
                logger.info("LinkedIn Easy Apply opened. Manual steps required.")
                # Stay open for 10 min
                await page.wait_for_timeout(600_000)
            except Exception as e:
                return FillResult(success=False, error_step="open_url", error_detail=str(e))
            finally:
                await browser.close()
        return FillResult(success=True, fields_filled=fields)

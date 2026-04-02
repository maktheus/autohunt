"""
SourcePlugin Protocol + JobRaw dataclass.
All scrapers must implement this interface.
Adding a new source = create a new file implementing SourcePlugin + register it.
"""
from dataclasses import dataclass, field
from typing import Any, Protocol, runtime_checkable


@dataclass
class JobRaw:
    """Raw job data before DB normalisation."""
    title: str
    company: str
    url: str
    description: str = ""
    remote: bool = False
    location: str = ""
    salary_raw: str = ""
    seniority: str = ""
    source: str = ""          # auto-filled by registry on save


@dataclass
class FillResult:
    success: bool
    fields_filled: dict[str, Any] = field(default_factory=dict)
    error_step: str | None = None
    error_detail: str | None = None


@runtime_checkable
class SourcePlugin(Protocol):
    """Interface every scraper plugin must satisfy."""
    source_id: str         # machine-readable: "gupy", "linkedin"
    display_name: str      # human: "Gupy", "LinkedIn"

    async def search(self, keyword: str, location: str = "") -> list[JobRaw]:
        """Search for jobs matching keyword. Returns raw job list."""
        ...

    async def inspect_form(self, url: str) -> dict[str, Any]:
        """
        Opens the job application URL and detects form fields.
        Returns dict: { "field_name": "detected_label", ... }
        """
        ...

    async def fill_form(self, url: str, fields: dict[str, Any]) -> FillResult:
        """
        Opens the job URL in headed browser, fills in the given fields,
        and stops before final submit (user clicks submit manually).
        """
        ...

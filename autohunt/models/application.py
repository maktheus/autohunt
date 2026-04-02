import uuid
from datetime import datetime
from enum import Enum
from typing import Optional
from sqlmodel import SQLModel, Field


class ApplicationStatus(str, Enum):
    applied = "applied"
    error = "error"
    manual_submit = "manual_submit"


class Application(SQLModel, table=True):
    """Immutable audit trail record created after confirm step."""
    id: str = Field(default_factory=lambda: str(uuid.uuid4()), primary_key=True)
    job_id: str = Field(foreign_key="job.id", index=True)
    applied_at: datetime = Field(default_factory=datetime.utcnow)
    portal: str                          # "gupy" | "linkedin" | etc.

    # Exact snapshots of what was sent — immutable after creation
    cv_text_used: str
    cover_letter_used: str
    fields_filled: str                   # JSON: { "field": "value", ... }

    status: ApplicationStatus = ApplicationStatus.applied
    error_detail: Optional[str] = None


class ApplicationRead(SQLModel):
    id: str
    job_id: str
    applied_at: datetime
    portal: str
    status: ApplicationStatus
    error_detail: Optional[str]

    # Enriched from Job join
    job_title: Optional[str] = None
    company: Optional[str] = None


class ApplicationDetail(ApplicationRead):
    cv_text_used: str
    cover_letter_used: str
    fields_filled: dict


class ApplicationListResponse(SQLModel):
    items: list[ApplicationRead]
    total: int

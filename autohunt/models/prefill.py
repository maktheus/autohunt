import uuid
from datetime import datetime, timedelta
from enum import Enum
from typing import Optional
from sqlmodel import SQLModel, Field
from autohunt.config import settings
from autohunt.models.application import ApplicationStatus


class DraftStatus(str, Enum):
    pending = "pending"
    confirmed = "confirmed"
    expired = "expired"


class PrefillDraft(SQLModel, table=True):
    """Short-lived editable snapshot before form submission."""
    id: str = Field(default_factory=lambda: str(uuid.uuid4()), primary_key=True)
    job_id: str = Field(foreign_key="job.id", index=True)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    expires_at: datetime = Field(
        default_factory=lambda: datetime.utcnow() + timedelta(
            minutes=settings.prefill_ttl_minutes
        )
    )
    # Editable LLM outputs
    cv_text: str
    cover_letter: str
    form_fields: str          # JSON: { "field_name": "proposed_value" }
    portal_detected: str
    warnings: str = "[]"      # JSON list of warning strings

    status: DraftStatus = DraftStatus.pending


class PrefillDraftRead(SQLModel):
    id: str
    job_id: str
    created_at: datetime
    expires_at: datetime
    cv_text: str
    cover_letter: str
    form_fields: dict
    portal_detected: str
    warnings: list[str]
    status: DraftStatus


class PrefillDraftUpdate(SQLModel):
    """Partial update — only editable fields."""
    cv_text: Optional[str] = None
    cover_letter: Optional[str] = None
    form_fields: Optional[dict] = None  # merged on top of existing fields


class ConfirmResponse(SQLModel):
    application_id: str
    status: ApplicationStatus
    cv_pdf_path: str
    message: str


# Avoid circular import — import here is fine for response model

"""
/api/v1/prefill — draft edit and confirm flow.
"""
import asyncio
import json
import logging
from datetime import datetime

import pyperclip
from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session

from autohunt.database import get_session
from autohunt.models.application import Application, ApplicationStatus
from autohunt.models.job import Job, JobStatus
from autohunt.models.prefill import (
    ConfirmResponse, DraftStatus, PrefillDraft, PrefillDraftRead, PrefillDraftUpdate,
)
from autohunt.services.pdf_exporter import pdf_exporter
from autohunt.services.scrapers.registry import registry

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/prefill", tags=["Prefill"])


def _draft_to_read(draft: PrefillDraft) -> PrefillDraftRead:
    return PrefillDraftRead(
        **draft.model_dump(exclude={"form_fields", "warnings"}),
        form_fields=json.loads(draft.form_fields),
        warnings=json.loads(draft.warnings),
    )


def _check_draft(draft: PrefillDraft | None) -> PrefillDraft:
    if not draft:
        raise HTTPException(404, detail={"detail": "Draft not found", "code": "DRAFT_NOT_FOUND"})
    if draft.expires_at < datetime.utcnow():
        draft.status = DraftStatus.expired
        raise HTTPException(410, detail={"detail": "Draft expired. Generate a new prefill.", "code": "DRAFT_EXPIRED"})
    if draft.status != DraftStatus.pending:
        raise HTTPException(409, detail={"detail": f"Draft already {draft.status}", "code": "DRAFT_CONFLICT"})
    return draft

@router.get("/{draft_id}", response_model=PrefillDraftRead)
def get_draft(draft_id: str, session: Session = Depends(get_session)):
    draft = session.get(PrefillDraft, draft_id)
    _check_draft(draft)
    return _draft_to_read(draft)


@router.patch("/{draft_id}", response_model=PrefillDraftRead)
def update_draft(
    draft_id: str,
    body: PrefillDraftUpdate,
    session: Session = Depends(get_session),
):
    draft = session.get(PrefillDraft, draft_id)
    _check_draft(draft)

    if body.cv_text is not None:
        draft.cv_text = body.cv_text
    if body.cover_letter is not None:
        draft.cover_letter = body.cover_letter
    if body.form_fields is not None:
        existing = json.loads(draft.form_fields)
        existing.update(body.form_fields)       # partial merge
        draft.form_fields = json.dumps(existing)

    session.add(draft)
    session.commit()
    session.refresh(draft)
    return _draft_to_read(draft)


@router.post("/{draft_id}/confirm", response_model=ConfirmResponse)
def confirm_draft(draft_id: str, session: Session = Depends(get_session)):
    draft = session.get(PrefillDraft, draft_id)
    _check_draft(draft)

    job = session.get(Job, draft.job_id)
    if not job:
        raise HTTPException(404, detail={"detail": "Job not found", "code": "JOB_NOT_FOUND"})

    # Guard: check not already applied
    from sqlmodel import select
    from autohunt.models.application import Application
    already = session.exec(
        select(Application).where(
            Application.job_id == draft.job_id,
            Application.status == ApplicationStatus.applied,
        )
    ).first()
    if already:
        raise HTTPException(409, detail={
            "detail": "Already applied to this job",
            "code": "ALREADY_APPLIED",
            "application_id": already.id,
        })

    form_fields = json.loads(draft.form_fields)

    # Generate PDF
    try:
        profile_name = form_fields.get("full_name", "Candidate")
        pdf_path = pdf_exporter.export(draft.cv_text, job.company, profile_name)
    except RuntimeError as e:
        raise HTTPException(500, detail={"detail": str(e), "code": "PDF_EXPORT_ERROR"})

    # Copy cover letter to clipboard
    try:
        pyperclip.copy(draft.cover_letter)
    except Exception:
        logger.warning("Could not copy to clipboard — pyperclip unavailable")

    # Trigger form fill via scraper plugin (headed browser, non-blocking start)
    fill_error: str | None = None
    try:
        plugin = registry.get(job.source)

        async def _fill():
            return await plugin.fill_form(job.url, form_fields)

        result = asyncio.run(_fill())
        if not result.success:
            fill_error = f"{result.error_step}: {result.error_detail}"
    except KeyError:
        fill_error = f"No scraper for source '{job.source}'"
    except Exception as e:
        fill_error = str(e)

    if fill_error:
        raise HTTPException(500, detail={"detail": f"Form filling failed — {fill_error}", "code": "PLAYWRIGHT_ERROR"})

    # Write audit trail
    application = Application(
        job_id=draft.job_id,
        portal=draft.portal_detected,
        cv_text_used=draft.cv_text,
        cover_letter_used=draft.cover_letter,
        fields_filled=draft.form_fields,
        status=ApplicationStatus.applied,
    )
    session.add(application)

    # Update draft + job status
    draft.status = DraftStatus.confirmed
    job.status = JobStatus.applied
    session.add(draft)
    session.add(job)
    session.commit()
    session.refresh(application)

    return ConfirmResponse(
        application_id=application.id,
        status=ApplicationStatus.applied,
        cv_pdf_path=str(pdf_path),
        message="Browser opened, form filled. Manual submit required.",
    )

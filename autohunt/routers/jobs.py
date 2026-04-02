"""
/api/v1/jobs — job listing, detail, status update and application trigger.
"""
import json
import logging
from typing import Optional

import pyperclip
from fastapi import APIRouter, Depends, HTTPException, Query, BackgroundTasks
from sqlmodel import Session, select, func

from autohunt.database import get_session
from autohunt.models.application import Application, ApplicationStatus
from autohunt.models.job import Job, JobDetail, JobListResponse, JobRead, JobStatus, JobStatusUpdate
from autohunt.models.prefill import PrefillDraft, PrefillDraftRead, DraftStatus
from autohunt.models.profile import UserProfile
from autohunt.services.llm.cv_adapter import cv_adapter_service
from autohunt.services.llm.cover import cover_letter_service
from autohunt.services.llm.matcher import matcher_service
from autohunt.services.pdf_exporter import pdf_exporter
from autohunt.services.scrapers.registry import registry

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/jobs", tags=["Jobs"])

# Valid status transitions
_ALLOWED_TRANSITIONS: dict[JobStatus, set[JobStatus]] = {
    JobStatus.new: {JobStatus.reviewed, JobStatus.rejected},
    JobStatus.reviewed: {JobStatus.applied, JobStatus.rejected, JobStatus.new},
    JobStatus.applied: set(),
    JobStatus.rejected: {JobStatus.new},
}


@router.get("", response_model=JobListResponse)
def list_jobs(
    status: Optional[JobStatus] = None,
    min_score: Optional[int] = Query(None, ge=0, le=100),
    source: Optional[str] = None,
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    session: Session = Depends(get_session),
):
    query = select(Job)
    if status:
        query = query.where(Job.status == status)
    if min_score is not None:
        query = query.where(Job.score >= min_score)
    if source:
        query = query.where(Job.source == source)

    total = session.exec(select(func.count()).select_from(query.subquery())).one()
    jobs = session.exec(query.order_by(Job.score.desc(), Job.created_at.desc()).offset(offset).limit(limit)).all()
    return JobListResponse(items=jobs, total=total)


@router.get("/{job_id}", response_model=JobDetail)
def get_job(job_id: str, session: Session = Depends(get_session)):
    job = session.get(Job, job_id)
    if not job:
        raise HTTPException(404, detail={"detail": "Job not found", "code": "JOB_NOT_FOUND"})

    detail = JobDetail.model_validate(job)
    if job.ai_pros:
        detail.ai_pros = json.loads(job.ai_pros)
    if job.ai_cons:
        detail.ai_cons = json.loads(job.ai_cons)
    if job.ai_keywords_matched:
        detail.ai_keywords_matched = json.loads(job.ai_keywords_matched)
    if job.ai_keywords_missing:
        detail.ai_keywords_missing = json.loads(job.ai_keywords_missing)
    return detail


@router.patch("/{job_id}/status", response_model=JobRead)
def update_job_status(
    job_id: str,
    body: JobStatusUpdate,
    session: Session = Depends(get_session),
):
    job = session.get(Job, job_id)
    if not job:
        raise HTTPException(404, detail={"detail": "Job not found", "code": "JOB_NOT_FOUND"})

    allowed = _ALLOWED_TRANSITIONS.get(job.status, set())
    if body.status not in allowed:
        raise HTTPException(400, detail={
            "detail": f"Invalid status transition: {job.status} → {body.status}",
            "code": "INVALID_TRANSITION",
        })

    job.status = body.status
    session.add(job)
    session.commit()
    session.refresh(job)
    return job


@router.post("/{job_id}/prefill", response_model=PrefillDraftRead)
def create_prefill(
    job_id: str,
    background_tasks: BackgroundTasks,
    session: Session = Depends(get_session),
):
    job = session.get(Job, job_id)
    if not job:
        raise HTTPException(404, detail={"detail": "Job not found", "code": "JOB_NOT_FOUND"})

    # Check for existing active draft
    existing = session.exec(
        select(PrefillDraft)
        .where(PrefillDraft.job_id == job_id, PrefillDraft.status == DraftStatus.pending)
    ).first()
    if existing:
        raise HTTPException(409, detail={
            "detail": "Active draft exists", "code": "DRAFT_EXISTS", "draft_id": existing.id
        })

    profile = session.get(UserProfile, 1)
    if not profile or not profile.resume_text:
        raise HTTPException(400, detail={"detail": "Profile not configured", "code": "PROFILE_MISSING"})

    try:
        must_haves = json.loads(profile.must_haves or "[]")
        deal_breakers = json.loads(profile.deal_breakers or "[]")

        adapted_cv = cv_adapter_service.adapt(job.title, job.description, profile.resume_text)
        cover = cover_letter_service.generate(job.title, job.company, job.description, profile.name, profile.resume_text)

        # Inspect form fields via scraper plugin
        warnings = []
        form_fields: dict = {
            "full_name": profile.name,
            "email": profile.email,
            "phone": profile.phone,
            "linkedin_url": profile.linkedin_url,
            "portfolio_url": profile.portfolio_url or "",
            "salary_expectation": profile.target_salary,
            "cover_letter": cover,
        }

        try:
            plugin = registry.get(job.source)
            detected = {}
            import asyncio
            detected = asyncio.run(plugin.inspect_form(job.url))
            for field in detected:
                if field not in form_fields:
                    form_fields[field] = ""
                    warnings.append(f"Campo '{field}' detectado no form — sem valor no perfil")
        except KeyError:
            warnings.append(f"Scraper '{job.source}' não conseguiu inspecionar o formulário ao vivo")

        if not profile.portfolio_url:
            warnings.append("'portfolio_url' não configurado no perfil")

        draft = PrefillDraft(
            job_id=job_id,
            cv_text=adapted_cv,
            cover_letter=cover,
            form_fields=json.dumps(form_fields),
            portal_detected=job.source,
            warnings=json.dumps(warnings),
        )
        session.add(draft)
        session.commit()
        session.refresh(draft)

    except RuntimeError as e:
        raise HTTPException(500, detail={"detail": str(e), "code": "LLM_ERROR"})

    return PrefillDraftRead(
        **draft.model_dump(exclude={"form_fields", "warnings"}),
        form_fields=json.loads(draft.form_fields),
        warnings=json.loads(draft.warnings),
    )

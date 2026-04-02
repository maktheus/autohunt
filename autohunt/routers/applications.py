"""
/api/v1/applications — audit trail of all submitted applications.
"""
import json
import logging
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlmodel import Session, select, func

from autohunt.database import get_session
from autohunt.models.application import (
    Application, ApplicationDetail, ApplicationListResponse, ApplicationRead, ApplicationStatus,
)
from autohunt.models.job import Job

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/applications", tags=["Applications"])


@router.get("", response_model=ApplicationListResponse)
def list_applications(
    status: Optional[ApplicationStatus] = None,
    portal: Optional[str] = None,
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    session: Session = Depends(get_session),
):
    query = select(Application)
    if status:
        query = query.where(Application.status == status)
    if portal:
        query = query.where(Application.portal == portal)

    total = session.exec(select(func.count()).select_from(query.subquery())).one()
    applications = session.exec(
        query.order_by(Application.applied_at.desc()).offset(offset).limit(limit)
    ).all()

    items = []
    for app in applications:
        job = session.get(Job, app.job_id)
        items.append(ApplicationRead(
            id=app.id,
            job_id=app.job_id,
            applied_at=app.applied_at,
            portal=app.portal,
            status=app.status,
            error_detail=app.error_detail,
            job_title=job.title if job else None,
            company=job.company if job else None,
        ))

    return ApplicationListResponse(items=items, total=total)


@router.get("/{application_id}", response_model=ApplicationDetail)
def get_application(application_id: str, session: Session = Depends(get_session)):
    app = session.get(Application, application_id)
    if not app:
        raise HTTPException(404, detail={"detail": "Application not found", "code": "APPLICATION_NOT_FOUND"})

    job = session.get(Job, app.job_id)
    return ApplicationDetail(
        id=app.id,
        job_id=app.job_id,
        applied_at=app.applied_at,
        portal=app.portal,
        status=app.status,
        error_detail=app.error_detail,
        job_title=job.title if job else None,
        company=job.company if job else None,
        cv_text_used=app.cv_text_used,
        cover_letter_used=app.cover_letter_used,
        fields_filled=json.loads(app.fields_filled),
    )

"""
/api/v1/config — user profile management.
"""
import json
import logging

from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session

from autohunt.database import get_session
from autohunt.models.profile import UserProfile, UserProfileRead, UserProfileUpdate

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/config", tags=["Config"])


def _profile_to_read(p: UserProfile) -> UserProfileRead:
    return UserProfileRead(
        name=p.name,
        email=p.email,
        phone=p.phone,
        linkedin_url=p.linkedin_url,
        portfolio_url=p.portfolio_url,
        target_salary=p.target_salary,
        resume_text=p.resume_text,
        must_haves=json.loads(p.must_haves or "[]"),
        deal_breakers=json.loads(p.deal_breakers or "[]"),
    )


@router.get("/profile", response_model=UserProfileRead)
def get_profile(session: Session = Depends(get_session)):
    profile = session.get(UserProfile, 1)
    if not profile or not profile.resume_text:
        raise HTTPException(404, detail={"detail": "Profile not configured. Use PUT to create.", "code": "PROFILE_MISSING"})
    return _profile_to_read(profile)


@router.put("/profile", response_model=UserProfileRead)
def upsert_profile(body: UserProfileUpdate, session: Session = Depends(get_session)):
    profile = session.get(UserProfile, 1)
    if not profile:
        profile = UserProfile(id=1)
        session.add(profile)

    for field, value in body.model_dump(exclude_none=True).items():
        if field in ("must_haves", "deal_breakers") and isinstance(value, list):
            setattr(profile, field, json.dumps(value))
        else:
            setattr(profile, field, value)

    session.commit()
    session.refresh(profile)
    return _profile_to_read(profile)

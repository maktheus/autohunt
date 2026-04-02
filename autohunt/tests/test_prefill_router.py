"""Tests for the prefill router."""

import json
from datetime import datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlmodel import SQLModel, Session, create_engine
from sqlmodel.pool import StaticPool

from autohunt.database import get_session
from autohunt.main import app
from autohunt.models.job import Job
from autohunt.models.prefill import PrefillDraft


@pytest.fixture(name="session")
def session_fixture():
    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    SQLModel.metadata.create_all(engine)
    with Session(engine) as session:
        yield session


@pytest.fixture(name="client")
def client_fixture(session: Session):
    def _override():
        yield session

    app.dependency_overrides[get_session] = _override
    client = TestClient(app, raise_server_exceptions=False)
    yield client
    app.dependency_overrides.clear()


def _seed_job(session: Session) -> Job:
    job = Job(
        title="Backend Engineer",
        company="Acme Corp",
        source="gupy",
        url="https://example.com/job/1",
        description="Python FastAPI AWS job",
        remote=True,
        score=85,
    )
    session.add(job)
    session.commit()
    session.refresh(job)
    return job


def _seed_draft(session: Session, job_id: str) -> PrefillDraft:
    draft = PrefillDraft(
        job_id=job_id,
        cv_text="cv",
        cover_letter="cover",
        form_fields=json.dumps({"full_name": "Test User"}),
        portal_detected="gupy",
        warnings="[]",
        expires_at=datetime.utcnow() + timedelta(hours=1),
    )
    session.add(draft)
    session.commit()
    session.refresh(draft)
    return draft


def test_get_prefill_draft_returns_payload(client, session):
    job = _seed_job(session)
    draft = _seed_draft(session, job.id)

    resp = client.get(f"/api/v1/prefill/{draft.id}")

    assert resp.status_code == 200
    data = resp.json()
    assert data["id"] == draft.id
    assert data["job_id"] == job.id
    assert data["form_fields"]["full_name"] == "Test User"


def test_get_prefill_draft_not_found(client):
    resp = client.get("/api/v1/prefill/nonexistent")

    assert resp.status_code == 404
    assert resp.json()["detail"]["code"] == "DRAFT_NOT_FOUND"

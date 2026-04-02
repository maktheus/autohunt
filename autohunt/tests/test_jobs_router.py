"""
Tests for the jobs router.
"""
import json
import pytest
from fastapi.testclient import TestClient
from sqlmodel import Session, SQLModel, create_engine
from sqlmodel.pool import StaticPool

from autohunt.main import app
from autohunt.database import get_session
from autohunt.models.job import Job, JobStatus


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


def _seed_job(session: Session, score: int = 85, status: str = "new") -> Job:
    job = Job(
        title="Backend Engineer",
        company="Acme Corp",
        source="gupy",
        url="https://example.com/job/1",
        description="Python FastAPI AWS job",
        remote=True,
        score=score,
    )
    job.status = status
    session.add(job)
    session.commit()
    session.refresh(job)
    return job


def test_list_jobs_empty(client):
    resp = client.get("/api/v1/jobs")
    assert resp.status_code == 200
    assert resp.json()["total"] == 0


def test_list_jobs_with_score_filter(client, session):
    _seed_job(session, score=90)
    _seed_job(session, score=30)

    resp = client.get("/api/v1/jobs?min_score=80")
    assert resp.status_code == 200
    data = resp.json()
    assert data["total"] == 1
    assert data["items"][0]["score"] == 90


def test_get_job_not_found(client):
    resp = client.get("/api/v1/jobs/nonexistent-id")
    assert resp.status_code == 404
    assert resp.json()["detail"]["code"] == "JOB_NOT_FOUND"


def test_patch_status_valid_transition(client, session):
    job = _seed_job(session)
    resp = client.patch(f"/api/v1/jobs/{job.id}/status", json={"status": "reviewed"})
    assert resp.status_code == 200
    assert resp.json()["status"] == "reviewed"


def test_patch_status_invalid_transition(client, session):
    job = _seed_job(session, status="applied")
    resp = client.patch(f"/api/v1/jobs/{job.id}/status", json={"status": "new"})
    assert resp.status_code == 400
    assert resp.json()["detail"]["code"] == "INVALID_TRANSITION"


def test_patch_status_invalid_value(client, session):
    job = _seed_job(session)
    resp = client.patch(f"/api/v1/jobs/{job.id}/status", json={"status": "banana"})
    assert resp.status_code == 422

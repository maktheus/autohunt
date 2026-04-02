import uuid
from datetime import datetime
from enum import Enum
from typing import Optional
from sqlmodel import SQLModel, Field


class JobStatus(str, Enum):
    new = "new"
    reviewed = "reviewed"
    applied = "applied"
    rejected = "rejected"


class JobBase(SQLModel):
    title: str
    company: str
    source: str                          # "gupy" | "linkedin" | "greenhouse"
    url: str
    description: str = ""
    remote: bool = False
    location: Optional[str] = None
    salary_raw: Optional[str] = None     # raw salary text from portal
    seniority: Optional[str] = None


class Job(JobBase, table=True):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()), primary_key=True)
    status: JobStatus = JobStatus.new
    score: Optional[int] = None          # 0-100 from LLM
    ai_pros: Optional[str] = None        # JSON list stored as text
    ai_cons: Optional[str] = None
    ai_reasoning: Optional[str] = None
    ai_keywords_matched: Optional[str] = None
    ai_keywords_missing: Optional[str] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)


class JobRead(JobBase):
    id: str
    status: JobStatus
    score: Optional[int]
    created_at: datetime
    updated_at: datetime


class JobDetail(JobRead):
    ai_pros: Optional[list[str]] = None
    ai_cons: Optional[list[str]] = None
    ai_reasoning: Optional[str] = None
    ai_keywords_matched: Optional[list[str]] = None
    ai_keywords_missing: Optional[list[str]] = None


class JobListResponse(SQLModel):
    items: list[JobRead]
    total: int


class JobStatusUpdate(SQLModel):
    status: JobStatus

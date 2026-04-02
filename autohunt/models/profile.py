from typing import Optional
from sqlmodel import SQLModel, Field


class UserProfile(SQLModel, table=True):
    id: int = Field(default=1, primary_key=True)  # singleton row
    name: str = ""
    email: str = ""
    phone: str = ""
    linkedin_url: str = ""
    portfolio_url: Optional[str] = None
    target_salary: str = "A combinar"

    # The core: full CV text, ingested by the user
    resume_text: str = ""

    # Preference filters used by LLM matcher
    must_haves: str = "[]"   # JSON list e.g. '["Remoto", "Python"]'
    deal_breakers: str = "[]"  # JSON list e.g. '["PHP", "Presencial"]'


class UserProfileRead(SQLModel):
    name: str
    email: str
    phone: str
    linkedin_url: str
    portfolio_url: Optional[str]
    target_salary: str
    resume_text: str
    must_haves: list[str]
    deal_breakers: list[str]


class UserProfileUpdate(SQLModel):
    name: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    linkedin_url: Optional[str] = None
    portfolio_url: Optional[str] = None
    target_salary: Optional[str] = None
    resume_text: Optional[str] = None
    must_haves: Optional[list[str]] = None
    deal_breakers: Optional[list[str]] = None

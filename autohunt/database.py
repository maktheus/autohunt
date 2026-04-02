from sqlmodel import SQLModel, create_engine, Session
from autohunt.config import settings

engine = create_engine(
    settings.db_url,
    echo=settings.debug,
    connect_args={"check_same_thread": False},
)


def create_db_and_tables() -> None:
    """Create all tables on startup."""
    SQLModel.metadata.create_all(engine)


def get_session():
    """FastAPI dependency for DB sessions."""
    with Session(engine) as session:
        yield session

from pydantic_settings import BaseSettings
from pathlib import Path


class Settings(BaseSettings):
    # --- Application ---
    app_name: str = "AutoHunt"
    app_version: str = "0.1.0"
    debug: bool = True

    # --- Database ---
    db_url: str = "sqlite:///./autohunt.db"

    # --- LLM (Ollama) ---
    ollama_host: str = "http://localhost:11434"
    ollama_model: str = "llama3.2:3b"

    # --- Scheduler ---
    scraper_interval_hours: int = 4

    # --- API ---
    api_prefix: str = "/api/v1"
    prefill_ttl_minutes: int = 120

    # --- Paths ---
    cv_output_dir: Path = Path("/tmp/autohunt_cvs")

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


settings = Settings()

# Ensure output directories exist
settings.cv_output_dir.mkdir(parents=True, exist_ok=True)

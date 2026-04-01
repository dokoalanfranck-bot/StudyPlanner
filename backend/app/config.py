from pydantic_settings import BaseSettings
from functools import lru_cache
import os


class Settings(BaseSettings):
    # Use SQLite for development if DATABASE_URL not set
    database_url: str = os.getenv(
        "DATABASE_URL",
        "sqlite:///./studyplanner.db"
    )
    secret_key: str = "change-me-in-production"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 60
    refresh_token_expire_days: int = 7

    google_client_id: str = ""
    google_client_secret: str = ""
    microsoft_client_id: str = ""
    microsoft_client_secret: str = ""

    frontend_url: str = "http://localhost:5173"
    max_upload_size_mb: int = 10
    upload_dir: str = "uploads"

    class Config:
        env_file = ".env"


@lru_cache
def get_settings() -> Settings:
    return Settings()

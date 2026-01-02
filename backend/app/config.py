import os
from functools import lru_cache

from pydantic import BaseModel


class Settings(BaseModel):
    """Application configuration loaded from environment variables."""

    database_url: str = os.getenv(
        "DATABASE_URL",
        "sqlite+aiosqlite:///./arena.db",
    )
    db_echo: bool = os.getenv("DB_ECHO", "1") == "1"


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached settings instance."""
    return Settings()

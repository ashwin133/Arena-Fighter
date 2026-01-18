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
    log_level: str = os.getenv("LOG_LEVEL", "INFO")
    jwt_secret: str = os.getenv("JWT_SECRET", "dev-secret-change-me")
    jwt_algorithm: str = os.getenv("JWT_ALGORITHM", "HS256")
    access_token_exp_minutes: int = int(os.getenv("ACCESS_TOKEN_EXP_MINUTES", "60"))


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached settings instance."""
    return Settings()

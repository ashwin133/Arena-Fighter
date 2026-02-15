from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application configuration loaded from environment variables."""

    model_config = SettingsConfigDict(env_file=".env", case_sensitive=False)

    database_url: str = "sqlite+aiosqlite:///./arena.db"
    db_echo: bool = True
    log_level: str = "INFO"
    jwt_secret: str = "dev-secret-change-me"
    jwt_algorithm: str = "HS256"
    jwt_id_field: str = "sub"
    access_token_exp_minutes: int = 60
    game_token_exp_seconds: int = 60
    game_server_ws_path: str = "/ws"
    service_secret: str = "dev-service-secret"
    default_run_id: str = "default-run"


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached settings instance."""
    return Settings()

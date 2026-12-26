import os

from pydantic_settings import BaseSettings, SettingsConfigDict

from app.room.config import SimulationConfig

SETTINGS_ENV_FILE_VAR = "GAME_SERVER_ENV_FILE"
DEFAULT_SETTINGS_ENV_FILE = ".env"


class GameServerSettings(BaseSettings, SimulationConfig):
    """Application configuration loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        case_sensitive=False,
        env_nested_delimiter="__",
    )

    jwt_secret: str = "dev-secret-change-me"
    jwt_algorithm: str = "HS256"
    jwt_id_field: str = "sub"
    service_secret: str = "dev-service-secret"
    backend_base_url: str = "http://backend:8000"
    snapshot_hz: int = 20
    state_log_interval_seconds: float = 5.0
    client_handshake_timeout_seconds: float = 5.0
    default_run_id: str = "lobby-1"


def load_settings() -> GameServerSettings:
    """Load settings using an overridable env file path."""
    env_file = os.getenv(SETTINGS_ENV_FILE_VAR, DEFAULT_SETTINGS_ENV_FILE)
    return GameServerSettings(_env_file=env_file)

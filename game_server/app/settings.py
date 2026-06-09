import math
import os

from pydantic import BaseModel, ConfigDict
from pydantic_settings import BaseSettings, SettingsConfigDict

from app.room.config import CombatConfig, MovementConfig, RoundConfig

SETTINGS_ENV_FILE_VAR = "GAME_SERVER_ENV_FILE"
DEFAULT_SETTINGS_ENV_FILE = ".env"


class ArenaSettings(BaseModel):
    """Arena dimensions used for simulation."""

    model_config = ConfigDict(frozen=True)

    width: float = 2000.0
    height: float = 2000.0


class GameServerSettings(BaseSettings):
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
    tick_hz: int = 60
    snapshot_hz: int = 20
    state_log_interval_seconds: float = 5.0
    arena: ArenaSettings = ArenaSettings()
    movement: MovementConfig = MovementConfig(
        player_speed=1000.0,
        air_resistance=0.4,
    )
    combat: CombatConfig = CombatConfig(
        gun_rotation_speed_rad_per_sec=math.pi / 5,
        fire_cooldown_seconds=0.625,
        projectile_speed=800.0,
        projectile_radius=4.0,
        projectile_lifetime_seconds=5.0,
        player_radius=30.0,
        gun_barrel_length=60.0,
    )
    round: RoundConfig = RoundConfig(
        round_length_seconds=60.0,
        round_end_ack_seconds=3.0,
        countdown_seconds=10.0,
    )
    client_handshake_timeout_seconds: float = 5.0
    default_run_id: str = "lobby-1"


def load_settings() -> GameServerSettings:
    """Load settings using an overridable env file path."""
    env_file = os.getenv(SETTINGS_ENV_FILE_VAR, DEFAULT_SETTINGS_ENV_FILE)
    return GameServerSettings(_env_file=env_file)

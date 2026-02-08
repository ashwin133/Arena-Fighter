from pydantic import BaseModel, ConfigDict
from pydantic_settings import BaseSettings, SettingsConfigDict

from app.room.config import CombatConfig, MovementConfig, RoundConfig


class ArenaSettings(BaseModel):
    """Arena dimensions used for simulation."""

    model_config = ConfigDict(frozen=True)

    width: float = 2000.0
    height: float = 2000.0


class GameServerSettings(BaseSettings):
    """Application configuration loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env", case_sensitive=False, env_nested_delimiter="__"
    )

    jwt_secret: str = "dev-secret-change-me"
    jwt_algorithm: str = "HS256"
    jwt_id_field: str = "sub"
    tick_hz: int = 60
    snapshot_hz: int = 20
    state_log_interval_seconds: float = 5.0
    arena: ArenaSettings = ArenaSettings()
    movement: MovementConfig = MovementConfig(
        player_speed=1000.0,
        air_resistance=0.4,
    )
    combat: CombatConfig = CombatConfig(
        gun_rotation_speed_rad_per_sec=3.141592653589793,
        fire_cooldown_seconds=1.0,
        projectile_speed=1200.0,
        projectile_radius=4.0,
        player_radius=10.0,
    )
    round: RoundConfig = RoundConfig(round_length_seconds=60.0)
    client_handshake_timeout_seconds: float = 5.0
    default_run_id: str = "default-run"

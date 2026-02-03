from pydantic_settings import BaseSettings, SettingsConfigDict


class GameServerSettings(BaseSettings):
    """Application configuration loaded from environment variables."""

    model_config = SettingsConfigDict(env_file=".env", case_sensitive=False)

    jwt_secret: str = "dev-secret-change-me"
    jwt_algorithm: str = "HS256"
    jwt_id_field: str = "sub"
    tick_hz: int = 60
    snapshot_hz: int = 20
    state_log_interval_seconds: float = 5.0
    player_speed: float = 1000.0
    gun_rotation_speed_rad_per_sec: float = 3.141592653589793
    fire_cooldown_seconds: float = 1.0
    projectile_speed: float = 1200.0
    projectile_radius: float = 4.0
    player_radius: float = 10.0
    round_length_seconds: float = 60.0
    arena_size: float = 2000.0
    client_handshake_timeout_seconds: float = 5.0
    air_resistance: float = 0.4
    default_run_id: str = "default-run"

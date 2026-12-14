from pydantic import BaseModel, ConfigDict, Field


class MovementConfig(BaseModel):
    """Movement tuning values for players."""

    model_config = ConfigDict(frozen=True)

    player_speed: float
    air_resistance: float


class CombatConfig(BaseModel):
    """Combat tuning values for projectiles and guns."""

    model_config = ConfigDict(frozen=True)

    gun_rotation_speed_rad_per_sec: float
    fire_cooldown_seconds: float
    hit_freeze_seconds: float = Field(default=2.0, ge=0)
    hit_cooldown_seconds: float = Field(default=3.0, ge=0)
    projectile_speed: float
    projectile_radius: float
    projectile_lifetime_seconds: float = 5.0
    player_radius: float
    gun_barrel_length: float = 20.0


class RoundConfig(BaseModel):
    """Round timing configuration."""

    model_config = ConfigDict(frozen=True)

    round_length_seconds: float
    round_end_ack_seconds: float = 3.0
    countdown_seconds: float = 10.0

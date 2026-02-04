from dataclasses import dataclass


@dataclass(frozen=True)
class MovementConfig:
    """Movement tuning values for players."""

    player_speed: float
    air_resistance: float


@dataclass(frozen=True)
class CombatConfig:
    """Combat tuning values for projectiles and guns."""

    gun_rotation_speed_rad_per_sec: float
    fire_cooldown_seconds: float
    projectile_speed: float
    projectile_radius: float
    player_radius: float


@dataclass(frozen=True)
class RoundConfig:
    """Round timing configuration."""

    round_length_seconds: float

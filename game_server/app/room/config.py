import math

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
    projectile_spawn_freeze_ticks: int = Field(default=3, ge=0)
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


class ArenaSettings(BaseModel):
    """Arena dimensions used for simulation."""

    model_config = ConfigDict(frozen=True)

    width: float = 2000.0
    height: float = 2000.0


class SimulationConfig(BaseModel):
    """Physics and timing defaults shared by live rooms and headless episodes."""

    model_config = ConfigDict(frozen=True)
    tick_hz: int = Field(default=60, gt=0)
    arena: ArenaSettings = ArenaSettings()
    movement: MovementConfig = MovementConfig(
        player_speed=1000.0,
        air_resistance=0.4,
    )
    combat: CombatConfig = CombatConfig(
        gun_rotation_speed_rad_per_sec=math.pi / 5,
        fire_cooldown_seconds=1.0,
        projectile_speed=800.0,
        projectile_radius=20.0,
        projectile_lifetime_seconds=5.0,
        player_radius=30.0,
        gun_barrel_length=60.0,
    )
    round: RoundConfig = RoundConfig(
        round_length_seconds=60.0,
        round_end_ack_seconds=3.0,
        countdown_seconds=10.0,
    )

    @property
    def dt(self) -> float:
        return 1.0 / self.tick_hz

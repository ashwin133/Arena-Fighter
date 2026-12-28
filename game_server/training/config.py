"""Configuration for the RL training pipeline."""

from pydantic import BaseModel, ConfigDict, Field

from app.room.config import SimulationConfig
from training.scenario import ArenaScenario
from training.tasks import EscapeCorner


class DodgeConfig(BaseModel):
    """Launch settings in seconds, arena units and degrees."""

    model_config = ConfigDict(frozen=True, extra="forbid", allow_inf_nan=False)
    spawn_interval: float | None = Field(gt=0)
    lifetime: float | None = Field(default=5, gt=0)
    ricochet: bool = True
    freeze_ticks: int = Field(default=3, ge=0, strict=True)
    homing: bool = False
    max_turn_rate: float | None = Field(default=None, gt=0)
    random_start: bool = False
    gamma: float = Field(default=0.99, ge=0, le=1)
    action_repeat: int = Field(default=1, gt=0, strict=True)
    rewards: dict[str, dict[str, float]] = Field(default_factory=dict)
    spawn_distance: float = Field(gt=0)
    projectile_speed: float = Field(gt=0)
    aim_std_degrees: float = Field(ge=0)
    duration_seconds: float = Field(gt=0)


class TrainingConfig(BaseModel):
    """Arena/episode-shape config for ArenaEnv.

    Algorithm hyperparameters (lr, hidden size, episodes) live in
    rl_sandbox.models.training.TrainingConfig — this dataclass only
    holds env-construction inputs.
    """

    model_config = ConfigDict(frozen=True, extra="forbid")

    simulation: SimulationConfig = SimulationConfig()
    max_opponents: int = 5
    max_projectiles: int = 10
    max_ticks_per_episode: int = 3600
    opponent_difficulties: tuple[str, ...] = ("easy",)
    round_length_seconds: float | None = None
    boundary_penalty_scale: float = 0.2
    boundary_zone_fraction: float = 0.15
    opponent_model_path: str | None = None

    scenario: ArenaScenario | None = None
    task: EscapeCorner | None = None
    dodge: DodgeConfig | None = None

    def resolved_simulation(self) -> SimulationConfig:
        """Apply the episode duration override without changing shared physics."""
        if self.round_length_seconds is None:
            return self.simulation
        rounds = self.simulation.round.model_copy(
            update={"round_length_seconds": self.round_length_seconds}
        )
        return self.simulation.model_copy(update={"round": rounds})

    @property
    def dt(self) -> float:
        return self.simulation.dt

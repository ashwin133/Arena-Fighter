"""Configuration for the RL training pipeline."""

from pydantic import BaseModel, ConfigDict

from app.room.config import SimulationConfig
from training.scenario import ArenaScenario
from training.tasks import EscapeCorner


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

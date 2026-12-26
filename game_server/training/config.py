"""Configuration for the RL training pipeline."""

from pydantic import BaseModel, ConfigDict

from app.room.config import SimulationConfig


class TrainingConfig(BaseModel):
    """Arena/episode-shape config for ArenaEnv.

    Algorithm hyperparameters (lr, hidden size, episodes) live in
    rl_sandbox.models.training.TrainingConfig — this dataclass only
    holds env-construction inputs.
    """

    model_config = ConfigDict(frozen=True)

    simulation: SimulationConfig = SimulationConfig()
    max_opponents: int = 5
    max_projectiles: int = 10
    max_ticks_per_episode: int = 3600
    opponent_difficulties: tuple[str, ...] = ("easy",)
    round_length_seconds: float | None = None
    boundary_penalty_scale: float = 0.2
    boundary_zone_fraction: float = 0.15
    opponent_model_path: str | None = None

    @property
    def dt(self) -> float:
        return self.simulation.dt

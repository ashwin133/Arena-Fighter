"""Configuration for the RL training pipeline."""

from pydantic import BaseModel, ConfigDict


class TrainingConfig(BaseModel):
    """Arena/episode-shape config for ArenaEnv.

    Algorithm hyperparameters (lr, hidden size, episodes) live in
    rl_sandbox.models.training.TrainingConfig — this dataclass only
    holds env-construction inputs.
    """

    model_config = ConfigDict(frozen=True)

    tick_hz: int = 60
    arena_width: float = 2000.0
    arena_height: float = 2000.0
    max_opponents: int = 5
    max_projectiles: int = 10
    max_ticks_per_episode: int = 3600
    opponent_difficulties: tuple[str, ...] = ("easy",)
    round_length_seconds: float = 60.0

    @property
    def dt(self) -> float:
        return 1.0 / float(self.tick_hz)

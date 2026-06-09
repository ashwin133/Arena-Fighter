"""Configuration for the RL training pipeline."""

from pydantic import BaseModel, ConfigDict

from training.rewards import SCORE_BOUNDARY_REWARD_POLICY, RewardPolicyId
from training.scenarios import COMBAT_EASY_SCENARIO, ScenarioId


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
    max_projectiles: int = 15
    max_ticks_per_episode: int = 3600
    opponent_difficulties: tuple[str, ...] = ("easy",)
    round_length_seconds: float = 60.0
    boundary_penalty_scale: float = 0.2
    boundary_zone_fraction: float = 0.15
    opponent_model_path: str | None = None
    reward_policy: RewardPolicyId = SCORE_BOUNDARY_REWARD_POLICY
    threat_penalty_scale: float = 0.05
    potential_shaping_scale: float = 0.1
    threat_horizon_seconds: float = 1.5
    potential_gamma: float = 0.99
    scenario: ScenarioId = COMBAT_EASY_SCENARIO

    @property
    def dt(self) -> float:
        return 1.0 / float(self.tick_hz)

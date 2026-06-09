"""Reward computation for ArenaEnv."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Literal

HIT_REWARD = 1.0
HIT_PENALTY_SCALE = 2.0
RewardPolicyId = Literal[
    "score_boundary",
    "score_boundary_threat",
    "score_boundary_potential",
    "score_boundary_threat_potential",
]
SCORE_BOUNDARY_REWARD_POLICY: RewardPolicyId = "score_boundary"
SCORE_BOUNDARY_THREAT_REWARD_POLICY: RewardPolicyId = "score_boundary_threat"
SCORE_BOUNDARY_POTENTIAL_REWARD_POLICY: RewardPolicyId = "score_boundary_potential"
SCORE_BOUNDARY_THREAT_POTENTIAL_REWARD_POLICY: RewardPolicyId = (
    "score_boundary_threat_potential"
)
SUPPORTED_REWARD_POLICIES: tuple[RewardPolicyId, ...] = (
    SCORE_BOUNDARY_REWARD_POLICY,
    SCORE_BOUNDARY_THREAT_REWARD_POLICY,
    SCORE_BOUNDARY_POTENTIAL_REWARD_POLICY,
    SCORE_BOUNDARY_THREAT_POTENTIAL_REWARD_POLICY,
)


@dataclass(frozen=True)
class RewardBreakdown:
    """Component-level reward diagnostics for one environment step."""

    policy: str
    score_reward: float
    boundary_penalty: float
    threat_penalty: float = 0.0
    potential_reward: float = 0.0
    threat_risk_before: float = 0.0
    threat_risk_after: float = 0.0

    @property
    def total(self) -> float:
        return (
            self.score_reward
            + self.boundary_penalty
            + self.threat_penalty
            + self.potential_reward
        )

    def to_info(self) -> dict[str, float | str]:
        return {**asdict(self), "total": self.total}


def compute_step_reward(prev_score: int, curr_score: int) -> float:
    """Reward derived from the per-tick change in the agent's score."""
    delta = curr_score - prev_score
    if delta >= 0:
        return HIT_REWARD * float(delta)
    return -HIT_PENALTY_SCALE * float(-delta)


def compute_boundary_penalty(
    *,
    x: float,
    y: float,
    arena_width: float,
    arena_height: float,
    boundary_zone_fraction: float,
    boundary_penalty_scale: float,
) -> float:
    """Return a smooth negative reward for occupying arena boundary zones."""
    if arena_width <= 0.0 or arena_height <= 0.0:
        raise ValueError("arena dimensions must be positive")
    if boundary_zone_fraction <= 0.0 or boundary_penalty_scale <= 0.0:
        return 0.0

    boundary_zone_width = min(arena_width, arena_height) * boundary_zone_fraction
    if boundary_zone_width <= 0.0:
        return 0.0

    nearest_boundary_distance = min(
        x,
        arena_width - x,
        y,
        arena_height - y,
    )
    if nearest_boundary_distance >= boundary_zone_width:
        return 0.0

    proximity = 1.0 - (nearest_boundary_distance / boundary_zone_width)
    return -boundary_penalty_scale * proximity


def compute_reward_breakdown(
    *,
    policy: str,
    prev_score: int,
    curr_score: int,
    x: float,
    y: float,
    arena_width: float,
    arena_height: float,
    boundary_zone_fraction: float,
    boundary_penalty_scale: float,
    threat_risk_before: float = 0.0,
    threat_risk_after: float = 0.0,
    threat_penalty_scale: float = 0.0,
    potential_shaping_scale: float = 0.0,
    potential_gamma: float = 0.99,
) -> RewardBreakdown:
    """Compute named reward-policy components for one step."""
    if policy not in SUPPORTED_REWARD_POLICIES:
        supported = ", ".join(SUPPORTED_REWARD_POLICIES)
        raise ValueError(f"Unsupported reward policy {policy!r}; expected {supported}")

    score_reward = compute_step_reward(prev_score, curr_score)
    boundary_penalty = compute_boundary_penalty(
        x=x,
        y=y,
        arena_width=arena_width,
        arena_height=arena_height,
        boundary_zone_fraction=boundary_zone_fraction,
        boundary_penalty_scale=boundary_penalty_scale,
    )
    threat_penalty = 0.0
    if policy in (
        SCORE_BOUNDARY_THREAT_REWARD_POLICY,
        SCORE_BOUNDARY_THREAT_POTENTIAL_REWARD_POLICY,
    ):
        threat_penalty = -max(0.0, threat_penalty_scale) * threat_risk_after

    potential_reward = 0.0
    if policy in (
        SCORE_BOUNDARY_POTENTIAL_REWARD_POLICY,
        SCORE_BOUNDARY_THREAT_POTENTIAL_REWARD_POLICY,
    ):
        potential_reward = max(0.0, potential_shaping_scale) * (
            threat_risk_before - potential_gamma * threat_risk_after
        )

    return RewardBreakdown(
        policy=policy,
        score_reward=score_reward,
        boundary_penalty=boundary_penalty,
        threat_penalty=threat_penalty,
        potential_reward=potential_reward,
        threat_risk_before=threat_risk_before,
        threat_risk_after=threat_risk_after,
    )

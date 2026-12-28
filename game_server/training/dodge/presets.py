"""Training activities assembled from the same three choices."""

from typing import Any

from .env import DodgeEnv
from .guidance import HomingGuidance
from .rewards import DangerPenalty, SurvivalReward, WallPenalty
from .spawning import SingleSpawner


def dodge_practice(**options: Any) -> DodgeEnv:
    return DodgeEnv(**options)


def homing_practice(
    *,
    max_turn_rate: float = 0.5,
    action_repeat: int = 6,
    danger_weight: float = 0,
    **options: Any,
) -> DodgeEnv:
    rewards = (
        [SurvivalReward(), DangerPenalty(danger_weight)]
        if danger_weight
        else [SurvivalReward()]
    )
    return DodgeEnv(
        guidance=HomingGuidance(max_turn_rate),
        action_repeat=action_repeat,
        rewards=rewards,
        **options,
    )


def pursuit_practice(
    *,
    projectile_speed: float = 400,
    spawn_distance: float = 600,
    wall_penalty: float = 0.005,
    random_start: bool = True,
    action_repeat: int = 6,
    **options: Any,
) -> DodgeEnv:
    return DodgeEnv(
        spawner=SingleSpawner(speed=projectile_speed, distance=spawn_distance),
        guidance=HomingGuidance(max_turn_rate=None),
        rewards=[SurvivalReward(), WallPenalty(weight=wall_penalty)],
        random_start=random_start,
        action_repeat=action_repeat,
        **options,
    )

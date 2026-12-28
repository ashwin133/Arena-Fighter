"""Compatibility import for the original straight-shot drill."""

from training.dodge import DodgeEnv, SurvivalReward

SURVIVAL_REWARD = SurvivalReward().per_tick
COMPLETION_BONUS = SurvivalReward().completion

__all__ = ["DodgeEnv", "SURVIVAL_REWARD", "COMPLETION_BONUS"]

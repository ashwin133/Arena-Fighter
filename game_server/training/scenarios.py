"""Training scenario definitions for curriculum learning."""

from __future__ import annotations

from typing import Literal

from app.room.bot_models import BotControlOutput, BotControlStrategy, BotWorldView
from app.room.round_phase import RoundPhase

ScenarioId = Literal[
    "combat_easy",
    "dodge_static_shooter",
    "dodge_moving_shooter",
    "self_play",
]

COMBAT_EASY_SCENARIO: ScenarioId = "combat_easy"
DODGE_STATIC_SHOOTER_SCENARIO: ScenarioId = "dodge_static_shooter"
DODGE_MOVING_SHOOTER_SCENARIO: ScenarioId = "dodge_moving_shooter"
SELF_PLAY_SCENARIO: ScenarioId = "self_play"
SUPPORTED_SCENARIOS: tuple[ScenarioId, ...] = (
    COMBAT_EASY_SCENARIO,
    DODGE_STATIC_SHOOTER_SCENARIO,
    DODGE_MOVING_SHOOTER_SCENARIO,
    SELF_PLAY_SCENARIO,
)


class StaticShooterStrategy(BotControlStrategy):
    """Stationary shooter for dodge-only curriculum stages."""

    def decide(self, view: BotWorldView) -> BotControlOutput:
        if view.phase is not RoundPhase.ACTIVE:
            return BotControlOutput(move_x=0.0, move_y=0.0, fire=False)
        return BotControlOutput(move_x=0.0, move_y=0.0, fire=True)


def is_dodge_only_scenario(scenario: ScenarioId) -> bool:
    return scenario in (
        DODGE_STATIC_SHOOTER_SCENARIO,
        DODGE_MOVING_SHOOTER_SCENARIO,
    )

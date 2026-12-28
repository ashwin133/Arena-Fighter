"""Additive rewards, evaluated once per simulation tick."""

import math
from dataclasses import dataclass

from app.game_objects.player import Player
from app.game_objects.projectile import Projectile
from app.room.config import SimulationConfig


@dataclass(frozen=True)
class Tick:
    agent: Player
    shots: list[Projectile]
    simulation: SimulationConfig
    outcome: str | None
    gamma: float


@dataclass(frozen=True)
class SurvivalReward:
    name = "survival"
    per_tick: float = 0.01
    hit: float = -1
    completion: float = 1

    def __call__(self, tick: Tick) -> float:
        if tick.outcome == "hit":
            return self.hit
        return self.per_tick + (self.completion if tick.outcome == "survived" else 0)


@dataclass(frozen=True)
class WallPenalty:
    name = "wall"
    weight: float = 0.005
    zone_fraction: float = 1 / 6

    def __post_init__(self) -> None:
        if not 0 < self.zone_fraction <= 0.5 or self.weight < 0:
            raise ValueError(
                "Expected a nonnegative weight and zone_fraction in (0, 0.5]"
            )

    def __call__(self, tick: Tick) -> float:
        if tick.outcome:
            return 0
        arena = tick.simulation.arena

        def cost(position: float, size: float) -> float:
            distance = min(position, size - position)
            return max(0.0, 1 - distance / (size * self.zone_fraction))

        return -self.weight * (
            cost(tick.agent.x, arena.width) + cost(tick.agent.y, arena.height)
        )


@dataclass
class DangerPenalty:
    """Potential shaping. Each environment owns its own previous danger."""

    name = "danger"
    weight: float = 0.1
    _previous = 0.0

    def __post_init__(self) -> None:
        if self.weight < 0:
            raise ValueError("Expected a nonnegative danger weight")

    def reset(self, tick: Tick) -> None:
        self._previous = self._danger(tick)

    def __call__(self, tick: Tick) -> float:
        danger = 0.0 if tick.outcome else self._danger(tick)
        adjustment = self.weight * (self._previous - tick.gamma * danger)
        self._previous = danger
        return adjustment

    def _danger(self, tick: Tick) -> float:
        combat = tick.simulation.combat
        radius = combat.player_radius + combat.projectile_radius
        return max(
            (_risk(tick.agent, shot, radius) for shot in tick.shots), default=0.0
        )


def _risk(agent: Player, shot: Projectile, radius: float) -> float:
    """Predict closest approach over the next second at current velocities."""
    dx, dy = shot.x - agent.x, shot.y - agent.y
    vx, vy = shot.vx - agent.vel_x, shot.vy - agent.vel_y
    speed_squared = vx * vx + vy * vy
    if not speed_squared:
        return 0
    seconds = -(dx * vx + dy * vy) / speed_squared
    if not 0 < seconds < 1 or seconds > shot.remaining_lifetime_seconds:
        return 0
    clearance = max(0.0, math.hypot(dx + seconds * vx, dy + seconds * vy) - radius)
    return max(0.0, 1 - clearance / 100) * (1 - seconds)


RewardFunction = SurvivalReward | WallPenalty | DangerPenalty

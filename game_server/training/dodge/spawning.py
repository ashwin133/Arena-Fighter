"""Launch schedule and initial trajectory. All randomness comes from Gym reset."""

import math
from dataclasses import dataclass

import numpy as np

from app.game_objects.player import Player
from app.game_objects.projectile import Projectile
from app.room.config import SimulationConfig


@dataclass(frozen=True)
class PeriodicSpawner:
    interval: float = 0.5
    distance: float = 600
    speed: float = 800
    aim_std_degrees: float = 10
    lifetime: float | None = 5
    ricochet: bool = True
    freeze_ticks: int = 3

    def due(self, tick: int, tick_hz: int) -> bool:
        return tick % round(self.interval * tick_hz) == 0


@dataclass(frozen=True)
class SingleSpawner:
    distance: float = 600
    speed: float = 400
    aim_std_degrees: float = 0
    lifetime: float | None = None
    ricochet: bool = False
    freeze_ticks: int = 0
    interval = None

    def due(self, tick: int, tick_hz: int) -> bool:
        return tick == 0


ProjectileSpawner = SingleSpawner | PeriodicSpawner


class _PassThroughProjectile(Projectile):
    def bounce_within_bounds(
        self, arena_width: float, arena_height: float, radius: float
    ) -> None:
        pass


def launch(
    spawner: ProjectileSpawner,
    agent: Player,
    projectile_id: str,
    config: SimulationConfig,
    rng: np.random.Generator,
) -> Projectile:
    x, y = _spawn_position(agent, spawner.distance, config, rng)
    target = math.atan2(agent.y - y, agent.x - x)
    angle = target + rng.normal(0, math.radians(spawner.aim_std_degrees))
    shot = Projectile if spawner.ricochet else _PassThroughProjectile
    return shot(
        projectile_id=projectile_id,
        owner_id="environment",
        x=x,
        y=y,
        vx=spawner.speed * math.cos(angle),
        vy=spawner.speed * math.sin(angle),
        lifetime_seconds=spawner.lifetime if spawner.lifetime is not None else math.inf,
        spawn_freeze_ticks=spawner.freeze_ticks,
    )


def _spawn_position(
    agent: Player, distance: float, config: SimulationConfig, rng: np.random.Generator
) -> tuple[float, float]:
    radius = config.combat.projectile_radius
    for _ in range(64):
        angle = rng.uniform(0, math.tau)
        x = agent.x + distance * math.cos(angle)
        y = agent.y + distance * math.sin(angle)
        if (
            radius <= x <= config.arena.width - radius
            and radius <= y <= config.arena.height - radius
        ):
            return x, y

    # The validated radius always fits along the inward diagonal, even in a corner.
    offset = distance / math.sqrt(2)
    return (
        agent.x + math.copysign(offset, config.arena.width / 2 - agent.x),
        agent.y + math.copysign(offset, config.arena.height / 2 - agent.y),
    )

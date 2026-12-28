import math
from dataclasses import dataclass

from app.game_objects.player import Player
from app.game_objects.projectile import Projectile


@dataclass(frozen=True)
class StraightGuidance:
    max_turn_rate = None

    def steer(self, shot: Projectile, agent: Player, dt: float) -> None:
        """Keep the launch heading and any subsequent wall reflections."""


@dataclass(frozen=True)
class HomingGuidance:
    max_turn_rate: float | None = 0.5

    def steer(self, shot: Projectile, agent: Player, dt: float) -> None:
        """Follow the shortest arc at constant speed. None allows an instant turn."""
        if shot.spawn_freeze_ticks:
            return
        dx, dy = agent.x - shot.x, agent.y - shot.y
        if dx == dy == 0:
            return
        target = math.atan2(dy, dx)
        if self.max_turn_rate is not None:
            heading = math.atan2(shot.vy, shot.vx)
            error = math.remainder(target - heading, math.tau)
            limit = self.max_turn_rate * dt
            target = heading + max(-limit, min(limit, error))
        speed = math.hypot(shot.vx, shot.vy)
        shot.vx = speed * math.cos(target)
        shot.vy = speed * math.sin(target)


ProjectileGuidance = StraightGuidance | HomingGuidance

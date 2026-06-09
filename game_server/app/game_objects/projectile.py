from __future__ import annotations

from app.protocol import ProjectileSnapshot


class Projectile:
    """Authoritative representation of a projectile in the game room."""

    def __init__(
        self,
        projectile_id: str,
        owner_id: str,
        x: float,
        y: float,
        vx: float,
        vy: float,
        lifetime_seconds: float = 5.0,
        spawn_freeze_ticks: int = 0,
    ) -> None:
        self.projectile_id = projectile_id
        self.owner_id = owner_id
        self.x = x
        self.y = y
        self.vx = vx
        self.vy = vy
        self.remaining_lifetime_seconds = max(0.0, lifetime_seconds)
        self.spawn_freeze_ticks = max(0, spawn_freeze_ticks)

    def snapshot(self) -> ProjectileSnapshot:
        """Create a snapshot payload for this projectile."""
        return ProjectileSnapshot(
            id=self.projectile_id,
            owner_id=self.owner_id,
            x=self.x,
            y=self.y,
            vx=self.vx,
            vy=self.vy,
        )

    def step(self, dt: float) -> None:
        """Advance the projectile position."""
        self.remaining_lifetime_seconds -= dt
        if self.spawn_freeze_ticks > 0:
            self.spawn_freeze_ticks -= 1
            return
        self.x += self.vx * dt
        self.y += self.vy * dt

    def is_expired(self) -> bool:
        """Return true when the projectile lifetime reaches zero."""
        return self.remaining_lifetime_seconds <= 0.0

    def bounce_within_bounds(
        self,
        arena_width: float,
        arena_height: float,
        radius: float,
    ) -> None:
        """Reflect velocity when the projectile intersects arena walls."""
        self.x, self.vx = self._reflect_axis(self.x, self.vx, radius, arena_width)
        self.y, self.vy = self._reflect_axis(self.y, self.vy, radius, arena_height)

    @staticmethod
    def _reflect_axis(
        value: float,
        velocity: float,
        min_value: float,
        max_domain: float,
    ) -> tuple[float, float]:
        max_value = max(min_value, max_domain - min_value)
        if max_value == min_value:
            return min_value, 0.0

        while value < min_value or value > max_value:
            if value < min_value:
                value = min_value + (min_value - value)
                velocity = abs(velocity)
                continue
            value = max_value - (value - max_value)
            velocity = -abs(velocity)

        return value, velocity

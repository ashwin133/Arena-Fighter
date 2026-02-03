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
    ) -> None:
        self.projectile_id = projectile_id
        self.owner_id = owner_id
        self.x = x
        self.y = y
        self.vx = vx
        self.vy = vy

    def snapshot(self) -> ProjectileSnapshot:
        """Create a snapshot payload for this projectile."""
        return ProjectileSnapshot(
            id=self.projectile_id,
            owner_id=self.owner_id,
            x=self.x,
            y=self.y,
        )

    def step(self, dt: float) -> None:
        """Advance the projectile position."""
        self.x += self.vx * dt
        self.y += self.vy * dt

    def is_out_of_bounds(self, arena_width: float, arena_height: float) -> bool:
        """Return true when the projectile exits the arena bounds."""
        return (
            self.x < 0.0
            or self.y < 0.0
            or self.x > arena_width
            or self.y > arena_height
        )

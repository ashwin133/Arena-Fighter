import asyncio

from fastapi import WebSocket

from app.game_objects.player import Player
from app.game_objects.projectile import Projectile
from app.room.clock import RoomClock
from app.room.projectile_ids import ProjectileIdGenerator


class RoomState:
    """Shared mutable state for a game room."""

    def __init__(self) -> None:
        """Initialize in-memory room state and synchronization primitives."""
        self.run_id: str | None = None
        self.tick: int = 0
        self.round: int = 1
        self.clock = RoomClock()
        self.players: dict[str, Player] = {}
        self.projectiles: list[Projectile] = []
        self.projectile_ids = ProjectileIdGenerator()
        self.connections: dict[str, WebSocket] = {}
        self.lock = asyncio.Lock()

    def reset_if_empty(self) -> bool:
        """Reset run metadata when no players remain."""
        if not self.players:
            self.run_id = None
            self.tick = 0
            self.round = 1
            self.clock.reset_all()
            self.projectiles = []
            self.projectile_ids.reset()
            return True
        return False

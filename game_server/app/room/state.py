import asyncio

from fastapi import WebSocket

from app.game_objects.player import Player
from app.game_objects.projectile import Projectile


class RoomState:
    """Shared mutable state for a game room."""

    def __init__(self) -> None:
        self.run_id: str | None = None
        self.tick: int = 0
        self.elapsed_seconds: float = 0.0
        self.round_elapsed_seconds: float = 0.0
        self.players: dict[str, Player] = {}
        self.projectiles: list[Projectile] = []
        self.next_projectile_id: int = 1
        self.connections: dict[str, WebSocket] = {}
        self.lock = asyncio.Lock()

    def reset_if_empty(self) -> bool:
        """Reset run metadata when no players remain."""
        if not self.players:
            self.run_id = None
            self.tick = 0
            self.elapsed_seconds = 0.0
            self.round_elapsed_seconds = 0.0
            self.projectiles = []
            self.next_projectile_id = 1
            return True
        return False

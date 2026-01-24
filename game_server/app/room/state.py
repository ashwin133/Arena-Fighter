import asyncio

from fastapi import WebSocket

from app.game_objects.player import Player


class RoomState:
    """Shared mutable state for a game room."""

    def __init__(self) -> None:
        self.run_id: str | None = None
        self.tick: int = 0
        self.players: dict[str, Player] = {}
        self.connections: dict[str, WebSocket] = {}
        self.lock = asyncio.Lock()

    def reset_if_empty(self) -> bool:
        """Reset run metadata when no players remain."""
        if not self.players:
            self.run_id = None
            self.tick = 0
            return True
        return False

import asyncio

from fastapi import WebSocket

from app.room.actions import PlayerAction
from app.room.state import GameState


class RoomSession:
    """Live lobby metadata. Access from the ticker and sockets under one lock."""

    def __init__(self, run_id: str | None = None, max_players: int = 16) -> None:
        self._initial_run_id = run_id
        self.run_id = run_id
        self.max_players = max(1, max_players)
        self.game = GameState()
        self.connections: dict[str, WebSocket] = {}
        self.last_seq: dict[str, int] = {}
        self.pending_actions: dict[str, PlayerAction] = {}
        self.lock = asyncio.Lock()

    def disconnect(self, player_id: str, websocket: WebSocket | None) -> None:
        """Ignore stale disconnects after a replacement connection has joined."""
        if websocket is not None and self.connections.get(player_id) is not websocket:
            return
        self.connections.pop(player_id, None)
        self.pending_actions.pop(player_id, None)
        self.last_seq.pop(player_id, None)
        self.game.players.pop(player_id, None)
        if self.game.reset_if_empty():
            self.reset_run_id()

    def reset_run_id(self) -> None:
        self.run_id = self._initial_run_id

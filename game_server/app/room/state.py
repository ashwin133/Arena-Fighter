import asyncio

from fastapi import WebSocket

from app.game_objects.player import Player
from app.game_objects.projectile import Projectile
from app.room.clock import RoomClock
from app.room.projectile_ids import ProjectileIdGenerator
from app.room.round_phase import RoundPhase
from app.room.round_standings import RoundStanding


class RoomState:
    """Shared mutable state for a game room."""

    def __init__(self, run_id: str | None = None, max_players: int = 16) -> None:
        """Initialize in-memory room state and synchronization primitives."""
        self._initial_run_id = run_id
        self.run_id: str | None = run_id
        self.max_players = max(1, max_players)
        self.tick: int = 0
        self.round: int = 1
        self.phase: RoundPhase = RoundPhase.WAITING
        self.phase_remaining_seconds: float = 0.0
        self.last_completed_round: int | None = None
        self.last_round_top_players: list[RoundStanding] = []
        self.clock = RoomClock()
        self.players: dict[str, Player] = {}
        self.projectiles: list[Projectile] = []
        self.projectile_ids = ProjectileIdGenerator()
        self.connections: dict[str, WebSocket] = {}
        self.lock = asyncio.Lock()

    def reset_if_empty(self) -> bool:
        """Reset run metadata when no players remain."""
        if not self.players:
            self.run_id = self._initial_run_id
            self.tick = 0
            self.round = 1
            self.phase = RoundPhase.WAITING
            self.phase_remaining_seconds = 0.0
            self.last_completed_round = None
            self.last_round_top_players = []
            self.clock.reset_all()
            self.projectiles = []
            self.projectile_ids.reset()
            return True
        return False

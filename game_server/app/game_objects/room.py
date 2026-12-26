from __future__ import annotations

from fastapi import WebSocket

from app.game_objects.player import Player
from app.protocol import InputMessage, SnapshotMessage
from app.receivers import PlayerEventReceiver
from app.room.actions import PlayerAction
from app.room.arena import Arena
from app.room.bot_models import BotControlStrategy
from app.room.combat_payload import combat_payload_from_config
from app.room.config import CombatConfig, MovementConfig, RoundConfig
from app.room.round_score_reporter import RoundScoreReporter
from app.room.round_standings import serialize_round_standings
from app.room.snapshots import RoomSnapshotBroadcaster
from app.room.spawn_strategy import SpawnStrategy
from app.room.state import RoomState
from app.room.ticker import RoomTicker


class RoomFullError(ValueError):
    """Raised when a lobby has reached its configured player limit."""


class GameRoom:
    """Facade that composes room services into a simple interface."""

    def __init__(
        self,
        tick_hz: int,
        snapshot_hz: int,
        arena: Arena,
        movement_config: MovementConfig,
        combat_config: CombatConfig,
        round_config: RoundConfig,
        run_id: str | None = None,
        max_players: int = 16,
        bot_strategies: list[BotControlStrategy] | None = None,
        round_score_reporter: RoundScoreReporter | None = None,
        state_log_interval_seconds: float = 0.0,
    ) -> None:
        self._state = RoomState(run_id=run_id, max_players=max_players)
        self._combat_config = combat_config
        self._spawn_strategy = SpawnStrategy(arena)
        self._ticker = RoomTicker(
            self._state,
            tick_hz,
            arena=arena,
            movement_config=movement_config,
            combat_config=combat_config,
            round_config=round_config,
            spawn_strategy=self._spawn_strategy,
            bot_strategies=bot_strategies,
            round_score_reporter=round_score_reporter,
        )
        self._state_log_interval_seconds = state_log_interval_seconds
        self._snapshots = RoomSnapshotBroadcaster(
            self._state,
            snapshot_hz,
            combat_config=self._combat_config,
            state_log_interval_seconds=self._state_log_interval_seconds,
        )

    @property
    def run_id(self) -> str | None:
        """Return the room's run/lobby identifier."""
        return self._state.run_id

    @property
    def max_players(self) -> int:
        """Return this room's maximum concurrent player count."""
        return self._state.max_players

    async def start(self) -> None:
        """Start room background loops."""
        await self._ticker.start()
        await self._snapshots.start()

    async def stop(self) -> None:
        """Stop room background loops."""
        await self._ticker.stop()
        await self._snapshots.stop()

    async def register(
        self, run_id: str, player_id: str, websocket: WebSocket
    ) -> PlayerEventReceiver:
        """
        Register a player connection with this room.

        The returned receiver has the room handler bound, so calling
        `receiver.run()` will apply inputs to this room.
        """
        async with self._state.lock:
            self._validate_or_initialize_run_locked(run_id)
            self._ensure_human_player_registered_locked(player_id)
            prior_websocket = self._state.connections.get(player_id)
            self._state.connections[player_id] = websocket

        if prior_websocket is not None and prior_websocket is not websocket:
            try:
                await prior_websocket.close(code=1000, reason="Replaced by new session")
            except Exception:
                pass

        async def handle_input(message: InputMessage) -> None:
            await self.update_input(player_id, message)

        return PlayerEventReceiver(
            websocket,
            handle_input,
            state_log_interval_seconds=self._state_log_interval_seconds,
        )

    def _validate_or_initialize_run_locked(self, run_id: str) -> None:
        """Ensure the room is bound to the requested run id."""
        if self._state.run_id is None:
            self._state.run_id = run_id
            self._state.tick = 0
            return
        if self._state.run_id != run_id:
            raise ValueError("Run id does not match room")

    def _ensure_human_player_registered_locked(self, player_id: str) -> None:
        """Create or reset the player object for a registering human session."""
        player = self._state.players.get(player_id)
        if player is not None:
            self._reset_player_input_state(player)
            return

        if len(self._state.players) >= self._state.max_players:
            if not self._evict_one_bot_locked():
                raise RoomFullError("Lobby is full.")
        self._spawn_human_player_locked(player_id)

    def _spawn_human_player_locked(self, player_id: str) -> None:
        """Spawn a new human player at a deterministic room spawn index."""
        spawn_x, spawn_y = self._spawn_strategy.spawn(len(self._state.players))
        self._state.players[player_id] = Player(player_id, spawn_x, spawn_y)

    async def unregister(
        self, player_id: str, websocket: WebSocket | None = None
    ) -> None:
        """Remove a player and their connection from the room."""
        async with self._state.lock:
            if websocket is not None:
                active_websocket = self._state.connections.get(player_id)
                if active_websocket is not websocket:
                    return
            self._state.connections.pop(player_id, None)
            self._state.players.pop(player_id, None)
            self._state.reset_if_empty()

    @staticmethod
    def _reset_player_input_state(player: Player) -> None:
        """Reset transient input state when replacing a player's websocket."""
        player.last_seq = 0
        player.accel_x = 0.0
        player.accel_y = 0.0
        player.fire_pressed = False

    def _evict_one_bot_locked(self) -> bool:
        """Remove a bot from the room to free capacity for an incoming human player."""
        bot_ids = sorted(
            player_id
            for player_id, player in self._state.players.items()
            if player.is_bot
        )
        if not bot_ids:
            return False
        self._state.players.pop(bot_ids[-1], None)
        return True

    async def update_input(self, player_id: str, message: InputMessage) -> None:
        """Apply input acceleration to a specific player."""
        async with self._state.lock:
            player = self._state.players.get(player_id)
            if player is None or message.seq < player.last_seq:
                return
            player.last_seq = message.seq
            player.apply_action(
                PlayerAction(message.move.x, message.move.y, message.fire)
            )

    async def build_snapshot_for(self, player_id: str) -> dict[str, object]:
        """Build a snapshot payload for a single player connection."""
        async with self._state.lock:
            players = list(self._state.players.values())
            projectiles = list(self._state.projectiles)
            lobby_id = self._state.run_id
            max_players = self._state.max_players
            tick = self._state.tick
            round_number = self._state.round
            phase = self._state.phase
            phase_remaining_seconds = self._state.phase_remaining_seconds
            elapsed_seconds = self._state.clock.elapsed_seconds
            round_elapsed_seconds = self._state.clock.round_elapsed_seconds
            last_completed_round = self._state.last_completed_round
            top_players = list(self._state.last_round_top_players)

        snapshots = {player.player_id: player.snapshot(False) for player in players}
        you_snapshot = snapshots.get(player_id)
        you = None
        if you_snapshot is not None:
            you = you_snapshot.model_copy(update={"is_you": True})
        message = SnapshotMessage(
            lobby_id=lobby_id,
            max_players=max_players,
            tick=tick,
            round=round_number,
            phase=phase,
            phase_remaining_seconds=phase_remaining_seconds,
            elapsed_seconds=elapsed_seconds,
            round_elapsed_seconds=round_elapsed_seconds,
            last_completed_round=last_completed_round,
            last_round_top_players=serialize_round_standings(top_players),
            you=you,
            players=list(snapshots.values()),
            projectiles=[projectile.snapshot() for projectile in projectiles],
            combat=combat_payload_from_config(self._combat_config),
        )
        return message.model_dump()

from __future__ import annotations

from fastapi import WebSocket

from app.game_objects.player import Player
from app.protocol import InputMessage, SnapshotMessage
from app.receivers import PlayerEventReceiver
from app.room.arena import Arena
from app.room.config import CombatConfig, MovementConfig, RoundConfig
from app.room.snapshots import RoomSnapshotBroadcaster
from app.room.spawn_strategy import SpawnStrategy
from app.room.state import RoomState
from app.room.ticker import RoomTicker


class GameRoom:
    """Facade that composes room services into a simple interface."""

    def __init__(
        self,
        tick_hz: int,
        snapshot_hz: int,
        player_speed: float,
        arena_size: float,
        air_resistance: float,
        gun_rotation_speed_rad_per_sec: float,
        fire_cooldown_seconds: float,
        projectile_speed: float,
        projectile_radius: float,
        player_radius: float,
        round_length_seconds: float,
        state_log_interval_seconds: float = 0.0,
    ) -> None:
        self._state = RoomState()
        arena = Arena(width=arena_size, height=arena_size)
        movement = MovementConfig(
            player_speed=player_speed,
            air_resistance=air_resistance,
        )
        combat = CombatConfig(
            gun_rotation_speed_rad_per_sec=gun_rotation_speed_rad_per_sec,
            fire_cooldown_seconds=fire_cooldown_seconds,
            projectile_speed=projectile_speed,
            projectile_radius=projectile_radius,
            player_radius=player_radius,
        )
        round_config = RoundConfig(round_length_seconds=round_length_seconds)
        self._spawn_strategy = SpawnStrategy(arena)
        self._ticker = RoomTicker(
            self._state,
            tick_hz,
            arena,
            movement,
            combat,
            round_config,
            self._spawn_strategy,
        )
        self._state_log_interval_seconds = state_log_interval_seconds
        self._snapshots = RoomSnapshotBroadcaster(
            self._state,
            snapshot_hz,
            state_log_interval_seconds=self._state_log_interval_seconds,
        )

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
            if self._state.run_id is None:
                self._state.run_id = run_id
                self._state.tick = 0
            elif self._state.run_id != run_id:
                raise ValueError("Run id does not match room")

            if player_id not in self._state.players:
                spawn_x, spawn_y = self._spawn_strategy.spawn(len(self._state.players))
                self._state.players[player_id] = Player(player_id, spawn_x, spawn_y)

            self._state.connections[player_id] = websocket

        async def handle_input(message: InputMessage) -> None:
            await self.update_input(
                player_id,
                message.move.x,
                message.move.y,
                message.seq,
            )

        return PlayerEventReceiver(
            websocket,
            handle_input,
            state_log_interval_seconds=self._state_log_interval_seconds,
        )

    async def unregister(self, player_id: str) -> None:
        """Remove a player and their connection from the room."""
        async with self._state.lock:
            self._state.connections.pop(player_id, None)
            self._state.players.pop(player_id, None)
            self._state.reset_if_empty()

    async def update_input(
        self, player_id: str, accel_x: float, accel_y: float, seq: int
    ) -> None:
        """Apply input acceleration to a specific player."""
        async with self._state.lock:
            player = self._state.players.get(player_id)
            if player is None:
                return
            player.apply_input(accel_x, accel_y, seq)

    async def build_snapshot_for(self, player_id: str) -> dict[str, object]:
        """Build a snapshot payload for a single player connection."""
        async with self._state.lock:
            players = list(self._state.players.values())
            projectiles = list(self._state.projectiles)
            tick = self._state.tick

        snapshots = {player.player_id: player.snapshot(False) for player in players}
        you_snapshot = snapshots.get(player_id)
        you = None
        if you_snapshot is not None:
            you = you_snapshot.model_copy(update={"is_you": True})
        message = SnapshotMessage(
            tick=tick,
            you=you,
            players=list(snapshots.values()),
            projectiles=[projectile.snapshot() for projectile in projectiles],
        )
        return message.model_dump()

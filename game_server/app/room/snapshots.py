import asyncio
import logging
import time
from typing import Any

from fastapi import WebSocket

from app.protocol import SnapshotMessage
from app.room.combat_payload import combat_payload_from_config
from app.room.config import CombatConfig
from app.room.round_standings import serialize_round_standings
from app.room.state import RoomState

logger = logging.getLogger(__name__)


class RoomSnapshotBroadcaster:
    """Broadcast periodic snapshots to connected clients."""

    def __init__(
        self,
        state: RoomState,
        snapshot_hz: int,
        combat_config: CombatConfig,
        state_log_interval_seconds: float = 0.0,
    ) -> None:
        """Initialize broadcast loop settings and cached combat payload."""
        self._state = state
        self._snapshot_hz = snapshot_hz
        self._combat_payload = combat_payload_from_config(combat_config)
        self._state_log_interval_seconds = max(state_log_interval_seconds, 0.0)
        self._last_state_log = 0.0
        self._task: asyncio.Task[None] | None = None

    async def start(self) -> None:
        """Start the snapshot loop."""
        if self._task is None:
            self._task = asyncio.create_task(self._run())

    async def stop(self) -> None:
        """Stop the snapshot loop."""
        if self._task is None:
            return
        self._task.cancel()
        try:
            await self._task
        except asyncio.CancelledError:
            pass

    async def _run(self) -> None:
        """Run the periodic snapshot build/send loop until cancelled."""
        interval = 1.0 / float(self._snapshot_hz)
        try:
            while True:
                start = time.perf_counter()
                payloads = await self._build_snapshots()
                await self._broadcast(payloads)
                await asyncio.sleep(max(0.0, interval - (time.perf_counter() - start)))
        except asyncio.CancelledError:
            pass

    async def _build_snapshots(
        self,
    ) -> list[tuple[str, WebSocket, dict[str, Any]]]:
        """Build per-connection snapshot payloads from shared room state."""
        async with self._state.lock:
            players = list(self._state.players.values())
            projectiles = list(self._state.projectiles)
            connections = list(self._state.connections.items())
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

        if not connections:
            return []

        snapshots = {player.player_id: player.snapshot(False) for player in players}
        players_list = list(snapshots.values())
        projectiles_list = [projectile.snapshot() for projectile in projectiles]
        if self._should_log_state():
            logger.info(
                "WS snapshot state: tick=%s players=%s connections=%s",
                tick,
                len(players_list),
                len(connections),
            )

        payloads: list[tuple[str, WebSocket, dict[str, Any]]] = []
        for player_id, websocket in connections:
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
                players=players_list,
                projectiles=projectiles_list,
                combat=self._combat_payload,
            )
            payloads.append((player_id, websocket, message.model_dump()))

        return payloads

    def _should_log_state(self) -> bool:
        """Return whether a periodic state log should be emitted this cycle."""
        if self._state_log_interval_seconds <= 0:
            return False
        now = time.monotonic()
        if now - self._last_state_log >= self._state_log_interval_seconds:
            self._last_state_log = now
            return True
        return False

    async def _broadcast(
        self, payloads: list[tuple[str, WebSocket, dict[str, Any]]]
    ) -> None:
        """Send payloads and prune connections that fail to receive snapshots."""
        if not payloads:
            return

        stale_connections: list[tuple[str, WebSocket]] = []
        for player_id, websocket, payload in payloads:
            try:
                await websocket.send_json(payload)
            except Exception:
                stale_connections.append((player_id, websocket))

        if not stale_connections:
            return

        async with self._state.lock:
            for player_id, stale_websocket in stale_connections:
                # Skip stale sockets that were already replaced by a newer session.
                active_websocket = self._state.connections.get(player_id)
                if active_websocket is not stale_websocket:
                    continue
                self._state.connections.pop(player_id, None)
                self._state.players.pop(player_id, None)
            self._state.reset_if_empty()

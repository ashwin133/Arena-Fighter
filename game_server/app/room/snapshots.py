import asyncio
import logging
import time
from typing import Any

from fastapi import WebSocket

from app.protocol import SnapshotMessage
from app.room.state import RoomState

logger = logging.getLogger(__name__)


class RoomSnapshotBroadcaster:
    """Broadcast periodic snapshots to connected clients."""

    def __init__(self, state: RoomState, snapshot_hz: int) -> None:
        self._state = state
        self._snapshot_hz = snapshot_hz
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
        async with self._state.lock:
            players = list(self._state.players.values())
            connections = list(self._state.connections.items())
            tick = self._state.tick

        if not connections:
            return []

        snapshots = {player.player_id: player.snapshot(False) for player in players}
        players_list = list(snapshots.values())
        logger.debug(
            "WS snapshot build: tick=%s players=%s connections=%s",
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
            message = SnapshotMessage(tick=tick, you=you, players=players_list)
            payloads.append((player_id, websocket, message.model_dump()))

        return payloads

    async def _broadcast(
        self, payloads: list[tuple[str, WebSocket, dict[str, Any]]]
    ) -> None:
        if not payloads:
            return

        stale_players: list[str] = []
        for player_id, websocket, payload in payloads:
            try:
                await websocket.send_json(payload)
            except Exception:
                stale_players.append(player_id)

        if not stale_players:
            return

        async with self._state.lock:
            for player_id in stale_players:
                self._state.connections.pop(player_id, None)
                self._state.players.pop(player_id, None)
            self._state.reset_if_empty()

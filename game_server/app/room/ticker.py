import asyncio
import time

from app.room.state import RoomState


class RoomTicker:
    """Drive the fixed-rate simulation tick for the room."""

    def __init__(
        self,
        state: RoomState,
        tick_hz: int,
        player_speed: float,
        arena_size: float,
        air_resistance: float,
    ) -> None:
        self._state = state
        self._tick_hz = tick_hz
        self._player_speed = player_speed
        self._arena_size = arena_size
        self._air_resistance = air_resistance
        self._task: asyncio.Task[None] | None = None

    async def start(self) -> None:
        """Start the tick loop."""
        if self._task is None:
            self._task = asyncio.create_task(self._run())

    async def stop(self) -> None:
        """Stop the tick loop."""
        if self._task is None:
            return
        self._task.cancel()
        try:
            await self._task
        except asyncio.CancelledError:
            pass

    async def _run(self) -> None:
        interval = 1.0 / float(self._tick_hz)
        try:
            while True:
                start = time.perf_counter()
                await self._tick(interval)
                await asyncio.sleep(max(0.0, interval - (time.perf_counter() - start)))
        except asyncio.CancelledError:
            pass

    async def _tick(self, dt: float) -> None:
        async with self._state.lock:
            for player in self._state.players.values():
                player.step(
                    dt,
                    self._player_speed,
                    self._arena_size,
                    self._air_resistance,
                )
            self._state.tick += 1

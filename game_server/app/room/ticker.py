import asyncio
import time

from app.room.round_score_reporter import (
    NoOpRoundScoreReporter,
    RoundScoreBatch,
    RoundScoreItem,
    RoundScoreReporter,
)
from app.room.session import RoomSession
from app.room.simulation import GameSimulation


class RoomTicker:
    """Drive the fixed-rate simulation tick for the room."""

    def __init__(
        self,
        session: RoomSession,
        simulation: GameSimulation,
        round_score_reporter: RoundScoreReporter | None = None,
    ) -> None:
        """Schedule the shared simulation and report completed rounds."""
        self._session = session
        self._state = session.game
        self._simulation = simulation
        self._round_score_reporter = round_score_reporter or NoOpRoundScoreReporter()
        self._task: asyncio.Task[None] | None = None

    async def start(self) -> None:
        """Start the tick loop."""
        if self._task is None:
            self._task = asyncio.create_task(self._run())

    async def stop(self) -> None:
        """Stop the tick loop."""
        if self._task is None:
            await self._round_score_reporter.close()
            return
        self._task.cancel()
        try:
            await self._task
        except asyncio.CancelledError:
            pass
        await self._round_score_reporter.close()

    async def _run(self) -> None:
        """Run the fixed-rate tick loop until the task is cancelled."""
        interval = self._simulation.dt
        try:
            while True:
                start = time.perf_counter()
                await self._tick(interval)
                await asyncio.sleep(max(0.0, interval - (time.perf_counter() - start)))
        except asyncio.CancelledError:
            pass

    async def _tick(self, dt: float) -> None:
        """Advance one simulation tick and emit round scores on round rollover."""
        async with self._session.lock:
            result = self._simulation.step(self._session.pending_actions, dt=dt)
            self._session.pending_actions.clear()
            if not self._state.players:
                self._session.reset_run_id()
            batch = self._score_batch() if result.round_finished else None
        if batch is not None:
            self._round_score_reporter.submit(batch)

    def _score_batch(self) -> RoundScoreBatch | None:
        """Capture human scores under the room lock before reporting outside it."""
        if self._session.run_id is None:
            return None
        scores = [
            RoundScoreItem(user_id=pid, score=player.score)
            for pid, player in sorted(self._state.players.items())
            if not player.is_bot
        ]
        return (
            RoundScoreBatch(run_id=self._session.run_id, scores=scores)
            if scores
            else None
        )

import asyncio
import time

from app.room.arena import Arena
from app.room.bot_models import BotControlStrategy
from app.room.bot_system import BotSystem
from app.room.config import CombatConfig, MovementConfig, RoundConfig
from app.room.player_system import PlayerSystem
from app.room.projectile_system import ProjectileSystem
from app.room.round_phase import RoundPhase
from app.room.round_score_reporter import (
    NoOpRoundScoreReporter,
    RoundScoreBatch,
    RoundScoreItem,
    RoundScoreReporter,
)
from app.room.round_system import RoundSystem
from app.room.score_system import ScoreSystem
from app.room.session import RoomSession
from app.room.spawn_strategy import SpawnStrategy


class RoomTicker:
    """Drive the fixed-rate simulation tick for the room."""

    def __init__(
        self,
        session: RoomSession,
        tick_hz: int,
        arena: Arena,
        movement_config: MovementConfig,
        combat_config: CombatConfig,
        round_config: RoundConfig,
        spawn_strategy: SpawnStrategy,
        bot_strategies: list[BotControlStrategy] | None = None,
        round_score_reporter: RoundScoreReporter | None = None,
    ) -> None:
        """Compose room simulation systems and initialize ticker internals."""
        self._session = session
        self._state = session.game
        self._tick_hz = tick_hz
        self._clock = self._state.clock
        self._player_system = PlayerSystem(arena, movement_config, combat_config)
        self._bot_system = BotSystem(
            spawn_strategy=spawn_strategy,
            strategies=bot_strategies or [],
        )
        self._score_system = ScoreSystem()
        self._projectile_system = ProjectileSystem(
            arena,
            combat_config,
            self._clock,
            self._state.projectile_ids,
            self._score_system,
        )
        self._round_system = RoundSystem(
            round_config,
            self._clock,
            spawn_strategy,
            self._state.projectile_ids,
        )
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
        interval = 1.0 / float(self._tick_hz)
        try:
            while True:
                start = time.perf_counter()
                await self._tick(interval)
                await asyncio.sleep(max(0.0, interval - (time.perf_counter() - start)))
        except asyncio.CancelledError:
            pass

    async def _tick(self, dt: float) -> None:
        """Advance one simulation tick and emit round scores on round rollover."""
        round_reset_score_batch = None
        async with self._session.lock:
            self._clock.advance_elapsed(dt)
            self._bot_system.sync_bots(self._state, self._session.max_players)
            if self._state.reset_if_empty():
                self._session.reset_run_id()
            self._round_system.maybe_start_round(self._state)
            bot_controls = self._bot_system.compute_bot_controls(self._state)
            for bot_id, ctrl in bot_controls.items():
                bot = self._state.players.get(bot_id)
                if bot is not None:
                    bot.apply_action(ctrl)
            if self._state.phase == RoundPhase.ACTIVE:
                self._clock.advance_round(dt)
                self._player_system.step_players(self._state.players.values(), dt)
                self._projectile_system.update(self._state, dt)
                self._state.tick += 1
            if self._round_system.step(self._state, dt):
                round_reset_score_batch = self._score_batch()
        # Score batches are only emitted when an active round transitions to round-end.
        if round_reset_score_batch is not None:
            self._round_score_reporter.submit(round_reset_score_batch)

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

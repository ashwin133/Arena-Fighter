"""The synchronous tick shared by multiplayer rooms and Gymnasium episodes."""

from collections.abc import Mapping
from dataclasses import dataclass

from app.room.actions import PlayerAction
from app.room.arena import Arena
from app.room.bot_models import BotControlStrategy
from app.room.bot_system import BotSystem
from app.room.config import SimulationConfig
from app.room.player_system import PlayerSystem
from app.room.projectile_system import ProjectileSystem
from app.room.round_phase import RoundPhase
from app.room.round_system import RoundSystem
from app.room.score_system import ScoreSystem
from app.room.spawn_strategy import SpawnStrategy
from app.room.state import GameState


@dataclass(frozen=True, slots=True)
class StepResult:
    tick: int
    round_finished: bool


class GameSimulation:
    """Advance a game without scheduling, network I/O, persistence or rewards."""

    def __init__(
        self,
        state: GameState,
        config: SimulationConfig,
        *,
        max_players: int,
        bot_strategies: list[BotControlStrategy] | None = None,
    ) -> None:
        self.state = state
        self.dt = config.dt
        self._max_players = max_players
        arena = Arena(config.arena.width, config.arena.height)
        self.spawn_strategy = SpawnStrategy(arena)
        self._bots = BotSystem(self.spawn_strategy, bot_strategies or [])
        self._players = PlayerSystem(arena, config.movement, config.combat)
        self._projectiles = ProjectileSystem(
            arena, config.combat, state.clock, state.projectile_ids, ScoreSystem()
        )
        self._rounds = RoundSystem(
            config.round, state.clock, self.spawn_strategy, state.projectile_ids
        )

    def prepare_round(self) -> None:
        """Populate bots and start eligible rounds without consuming a tick."""
        self._bots.sync_bots(self.state, self._max_players)
        self.state.reset_if_empty()
        self._rounds.maybe_start_round(self.state)

    def step(
        self, actions: Mapping[str, PlayerAction], *, dt: float | None = None
    ) -> StepResult:
        """Apply new inputs. Fighters hold their previous controls between packets."""
        if dt is None:
            dt = self.dt
        state = self.state
        state.clock.advance_elapsed(dt)
        self.prepare_round()

        controls = self._bots.compute_bot_controls(state)
        controls.update(actions)
        for player_id, action in controls.items():
            state.players[player_id].apply_action(action)

        if state.phase == RoundPhase.ACTIVE:
            state.clock.advance_round(dt)
            self._players.step_players(state.players.values(), dt)
            self._projectiles.update(state, dt)
            state.tick += 1

        finished = self._rounds.step(state, dt)
        return StepResult(tick=state.tick, round_finished=finished)

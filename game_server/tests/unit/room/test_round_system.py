from app.game_objects.player import Bot, Player
from app.room.arena import Arena
from app.room.bot_models import BOT_PROFILES
from app.room.bot_strategies import HeuristicBotStrategy
from app.room.clock import RoomClock
from app.room.config import RoundConfig
from app.room.projectile_ids import ProjectileIdGenerator
from app.room.round_phase import RoundPhase
from app.room.round_system import RoundSystem
from app.room.spawn_strategy import SpawnStrategy
from app.room.state import RoomState


def _build_round_system(*, round_length_seconds: float = 60.0) -> RoundSystem:
    arena = Arena(width=1000.0, height=1000.0)
    return RoundSystem(
        round_config=RoundConfig(round_length_seconds=round_length_seconds),
        clock=RoomClock(),
        spawn_strategy=SpawnStrategy(arena),
        projectile_ids=ProjectileIdGenerator(),
    )


def test_maybe_start_round_starts_when_human_present() -> None:
    state = RoomState()
    state.players["human-1"] = Player("human-1", 0.0, 0.0)
    system = _build_round_system()

    system.maybe_start_round(state)

    assert state.phase == RoundPhase.ACTIVE


def test_maybe_start_round_does_not_start_with_only_bots() -> None:
    # _has_human_players must gate the round start independently of sync_bots.
    state = RoomState()
    state.players["bot-1"] = Bot(
        "bot-1", 0.0, 0.0, strategy=HeuristicBotStrategy(BOT_PROFILES["medium"])
    )
    system = _build_round_system()

    system.maybe_start_round(state)

    assert state.phase == RoundPhase.WAITING


def test_maybe_start_round_does_not_start_with_empty_room() -> None:
    state = RoomState()
    system = _build_round_system()

    system.maybe_start_round(state)

    assert state.phase == RoundPhase.WAITING


def test_advance_countdown_returns_to_waiting_when_only_bots_remain() -> None:
    # If humans leave during countdown, the next round must not start.
    state = RoomState()
    state.phase = RoundPhase.COUNTDOWN
    state.phase_remaining_seconds = 0.0
    state.players["bot-1"] = Bot(
        "bot-1", 0.0, 0.0, strategy=HeuristicBotStrategy(BOT_PROFILES["medium"])
    )
    system = _build_round_system()

    system.step(state, dt=0.0)

    assert state.phase == RoundPhase.WAITING

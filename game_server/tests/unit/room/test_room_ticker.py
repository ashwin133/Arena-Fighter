import asyncio
import math

import pytest

from app.game_objects.player import Bot, Player
from app.game_objects.projectile import Projectile
from app.room.actions import PlayerAction
from app.room.bot_models import BOT_PROFILES, BotControlStrategy
from app.room.bot_strategies import HeuristicBotStrategy
from app.room.config import (
    ArenaSettings,
    CombatConfig,
    MovementConfig,
    RoundConfig,
    SimulationConfig,
)
from app.room.round_phase import RoundPhase
from app.room.round_score_reporter import RoundScoreBatch, RoundScoreReporter
from app.room.round_standings import RoundStanding
from app.room.session import RoomSession
from app.room.simulation import GameSimulation
from app.room.state import GameState
from app.room.ticker import RoomTicker


class RecordingRoundScoreReporter(RoundScoreReporter):
    """Test double for capturing reported round score payloads."""

    def __init__(self) -> None:
        self.submissions: list[RoundScoreBatch] = []

    def submit(self, batch: RoundScoreBatch) -> None:
        self.submissions.append(batch)

    async def close(self) -> None:
        return None


def _build_ticker(
    state: GameState,
    *,
    arena_size: float = 100.0,
    tick_hz: int = 60,
    spawn_delay: int = 3,
    player_speed: float = 10.0,
    air_resistance: float = 0.0,
    gun_rotation_speed_rad_per_sec: float = 0.0,
    fire_cooldown_seconds: float = 999.0,
    projectile_speed: float = 10.0,
    projectile_radius: float = 2.0,
    projectile_lifetime_seconds: float = 5.0,
    player_radius: float = 5.0,
    gun_barrel_length: float = 20.0,
    round_length_seconds: float = 60.0,
    bot_strategies: list[BotControlStrategy] | None = None,
    round_score_reporter: RoundScoreReporter | None = None,
) -> RoomTicker:
    arena = ArenaSettings(width=arena_size, height=arena_size)
    movement = MovementConfig(
        player_speed=player_speed,
        air_resistance=air_resistance,
    )
    combat = CombatConfig(
        gun_rotation_speed_rad_per_sec=gun_rotation_speed_rad_per_sec,
        fire_cooldown_seconds=fire_cooldown_seconds,
        projectile_speed=projectile_speed,
        projectile_spawn_freeze_ticks=spawn_delay,
        projectile_radius=projectile_radius,
        projectile_lifetime_seconds=projectile_lifetime_seconds,
        player_radius=player_radius,
        gun_barrel_length=gun_barrel_length,
    )
    round_config = RoundConfig(round_length_seconds=round_length_seconds)
    session = RoomSession(run_id="run-123")
    session.game = state
    config = SimulationConfig(
        tick_hz=tick_hz,
        arena=arena,
        movement=movement,
        combat=combat,
        round=round_config,
    )
    simulation = GameSimulation(
        state, config, max_players=session.max_players, bot_strategies=bot_strategies
    )
    return RoomTicker(session, simulation, round_score_reporter)


def test_room_ticker_advances_players() -> None:
    state = GameState()
    player = Player("player", 0.0, 0.0)
    player.apply_action(PlayerAction(move_x=1.0))
    state.players[player.player_id] = player

    ticker = _build_ticker(state)
    asyncio.run(ticker._tick(1.0))

    assert player.x == 10.0
    assert state.tick == 1


def test_room_ticker_rotates_gun() -> None:
    state = GameState()
    player = Player("player", 0.0, 0.0)
    state.players[player.player_id] = player

    ticker = _build_ticker(
        state,
        gun_rotation_speed_rad_per_sec=math.pi,
    )
    asyncio.run(ticker._tick(1.0))

    assert player.gun_angle == pytest.approx(math.pi)


def test_room_ticker_rotates_bot_gun_via_player_system() -> None:
    # PlayerSystem._rotate_gun handles all players uniformly — both human and
    # bot guns rotate at the same configured speed.
    state = GameState()
    state.phase = RoundPhase.ACTIVE
    human = Player("human", 500.0, 500.0)
    bot = Bot("bot-1", 0.0, 0.0, strategy=HeuristicBotStrategy(BOT_PROFILES["medium"]))
    state.players = {human.player_id: human, bot.player_id: bot}

    ticker = _build_ticker(
        state,
        bot_strategies=[HeuristicBotStrategy(BOT_PROFILES["medium"])],
        gun_rotation_speed_rad_per_sec=math.pi,
    )
    asyncio.run(ticker._tick(1.0))

    # Both human and bot guns should rotate by the same amount.
    assert bot.gun_angle == pytest.approx(math.pi)
    assert human.gun_angle == pytest.approx(math.pi)


def test_room_ticker_spawns_projectiles_on_cooldown() -> None:
    state = GameState()
    player = Player("player", 0.0, 0.0)
    player.fire_pressed = True
    state.players[player.player_id] = player

    ticker = _build_ticker(
        state,
        fire_cooldown_seconds=SimulationConfig().combat.fire_cooldown_seconds,
        gun_rotation_speed_rad_per_sec=0.0,
        projectile_speed=12.0,
    )
    asyncio.run(ticker._tick(1.0))

    assert len(state.projectiles) == 1
    projectile = state.projectiles[0]
    assert projectile.owner_id == player.player_id
    assert projectile.vx == pytest.approx(12.0)
    assert projectile.vy == pytest.approx(0.0)

    asyncio.run(ticker._tick(0.5))
    assert len(state.projectiles) == 1

    asyncio.run(ticker._tick(0.5))
    assert len(state.projectiles) == 2


def test_room_ticker_spawns_projectile_from_gun_tip() -> None:
    state = GameState()
    player = Player("player", 30.0, 40.0)
    player.gun_angle = math.pi / 2
    player.fire_pressed = True
    player.last_fire_time = -1.0
    state.players[player.player_id] = player

    ticker = _build_ticker(
        state,
        fire_cooldown_seconds=1.0,
        projectile_speed=0.0,
        player_radius=5.0,
        gun_barrel_length=9.0,
    )
    asyncio.run(ticker._tick(0.0))

    assert len(state.projectiles) == 1
    projectile = state.projectiles[0]
    assert projectile.x == pytest.approx(30.0)
    assert projectile.y == pytest.approx(54.0)


def test_room_ticker_does_not_move_new_projectile_on_spawn_tick() -> None:
    state = GameState()
    player = Player("player", 30.0, 40.0)
    player.gun_angle = 0.0
    player.fire_pressed = True
    player.last_fire_time = -1.0
    state.players[player.player_id] = player

    ticker = _build_ticker(
        state,
        fire_cooldown_seconds=1.0,
        projectile_speed=1000.0,
        player_radius=5.0,
        gun_barrel_length=9.0,
    )
    asyncio.run(ticker._tick(1.0))

    assert len(state.projectiles) == 1
    projectile = state.projectiles[0]
    assert projectile.x == pytest.approx(44.0)
    assert projectile.y == pytest.approx(40.0)


def test_room_ticker_freezes_new_projectile_for_configured_ticks() -> None:
    state = GameState()
    player = Player("player", 30.0, 40.0)
    player.gun_angle = 0.0
    player.fire_pressed = True
    player.last_fire_time = -1.0
    state.players[player.player_id] = player

    ticker = _build_ticker(
        state,
        tick_hz=60,
        fire_cooldown_seconds=1.0,
        projectile_speed=120.0,
        player_radius=5.0,
        gun_barrel_length=9.0,
    )

    asyncio.run(ticker._tick(1.0 / 60.0))
    assert len(state.projectiles) == 1
    projectile = state.projectiles[0]
    assert projectile.x == pytest.approx(44.0)
    assert projectile.y == pytest.approx(40.0)

    asyncio.run(ticker._tick(1.0 / 60.0))
    assert projectile.x == pytest.approx(44.0)
    assert projectile.y == pytest.approx(40.0)

    asyncio.run(ticker._tick(1.0 / 60.0))
    assert projectile.x == pytest.approx(44.0)
    assert projectile.y == pytest.approx(40.0)

    asyncio.run(ticker._tick(1.0 / 60.0))
    assert projectile.x == pytest.approx(44.0)
    assert projectile.y == pytest.approx(40.0)

    asyncio.run(ticker._tick(1.0 / 60.0))
    assert projectile.x > 44.0


def test_room_ticker_bounces_projectiles_off_walls() -> None:
    state = GameState()
    state.phase = RoundPhase.ACTIVE
    state.players["player"] = Player("player", 10.0, 10.0)
    state.projectiles = [
        Projectile(
            "projectile-1",
            owner_id="player",
            x=98.0,
            y=50.0,
            vx=10.0,
            vy=0.0,
            lifetime_seconds=5.0,
        )
    ]

    ticker = _build_ticker(state, arena_size=100.0, projectile_radius=2.0)
    asyncio.run(ticker._tick(0.5))

    assert len(state.projectiles) == 1
    assert state.projectiles[0].vx < 0.0
    assert state.projectiles[0].x <= 98.0


def test_room_ticker_expires_projectile_after_lifetime() -> None:
    state = GameState()
    state.phase = RoundPhase.ACTIVE
    state.projectiles = [
        Projectile(
            "projectile-1",
            owner_id="player",
            x=40.0,
            y=50.0,
            vx=0.0,
            vy=0.0,
            lifetime_seconds=0.1,
        )
    ]

    ticker = _build_ticker(state, arena_size=100.0, projectile_lifetime_seconds=0.1)
    asyncio.run(ticker._tick(0.1))

    assert state.projectiles == []


def test_room_ticker_scores_hits_and_removes_projectile() -> None:
    state = GameState()
    state.phase = RoundPhase.ACTIVE
    shooter = Player("player-a", 0.0, 0.0)
    target = Player("player-b", 5.0, 0.0)
    shooter.score = 4
    target.score = 1
    state.players = {shooter.player_id: shooter, target.player_id: target}
    state.projectiles = [
        Projectile(
            "projectile-1",
            owner_id=shooter.player_id,
            x=4.0,
            y=0.0,
            vx=0.0,
            vy=0.0,
            lifetime_seconds=5.0,
        )
    ]

    ticker = _build_ticker(
        state,
        fire_cooldown_seconds=999.0,
        projectile_speed=0.0,
        projectile_radius=1.0,
        player_radius=2.0,
    )
    asyncio.run(ticker._tick(0.1))

    assert shooter.score == 5
    assert target.score == 0
    assert state.projectiles == []


def test_room_ticker_allows_projectile_self_hit() -> None:
    state = GameState()
    state.phase = RoundPhase.ACTIVE
    player = Player("player-a", 10.0, 10.0)
    state.players = {player.player_id: player}
    state.projectiles = [
        Projectile(
            "projectile-1",
            owner_id=player.player_id,
            x=10.0,
            y=10.0,
            vx=0.0,
            vy=0.0,
            lifetime_seconds=5.0,
        )
    ]

    ticker = _build_ticker(
        state,
        fire_cooldown_seconds=999.0,
        projectile_speed=0.0,
        projectile_radius=1.0,
        player_radius=2.0,
    )
    asyncio.run(ticker._tick(0.1))

    assert player.score == -1
    assert state.projectiles == []


def test_room_ticker_resets_round_state() -> None:
    state = GameState()
    state.phase = RoundPhase.ACTIVE
    player_a = Player("player-a", 10.0, 10.0)
    player_b = Player("player-b", 20.0, 20.0)
    player_a.score = 4
    player_b.score = 2
    player_a.vel_x = 5.0
    player_b.vel_y = -3.0
    state.players = {player_a.player_id: player_a, player_b.player_id: player_b}
    state.projectiles = [
        Projectile(
            "projectile-1",
            owner_id=player_a.player_id,
            x=5.0,
            y=5.0,
            vx=1.0,
            vy=1.0,
            lifetime_seconds=5.0,
        )
    ]
    state.clock.round_elapsed_seconds = 59.5
    reporter = RecordingRoundScoreReporter()

    ticker = _build_ticker(
        state,
        arena_size=100.0,
        fire_cooldown_seconds=999.0,
        gun_rotation_speed_rad_per_sec=0.0,
        round_length_seconds=60.0,
        round_score_reporter=reporter,
    )
    asyncio.run(ticker._tick(1.0))

    assert state.phase == RoundPhase.ROUND_END
    assert state.phase_remaining_seconds == pytest.approx(3.0)
    assert state.last_completed_round == 1
    assert state.last_round_top_players == [
        RoundStanding(rank=1, player_id="player-a", score=4),
        RoundStanding(rank=2, player_id="player-b", score=2),
    ]
    assert state.round == 1
    assert player_a.score == 4
    assert player_b.score == 2
    assert player_a.vel_x == 5.0
    assert player_b.vel_y == -3.0
    assert len(reporter.submissions) == 1
    round_scores = reporter.submissions[0]
    assert round_scores.run_id == "run-123"
    assert {item.user_id: item.score for item in round_scores.scores} == {
        "player-a": 4,
        "player-b": 2,
    }


def test_room_ticker_waits_for_players_before_round_starts() -> None:
    state = GameState()
    ticker = _build_ticker(state)

    asyncio.run(ticker._tick(1.0))

    assert state.phase == RoundPhase.WAITING
    assert state.clock.round_elapsed_seconds == pytest.approx(0.0)
    assert state.tick == 0


def test_room_ticker_waits_with_only_bot_players() -> None:
    # sync_bots evicts bots when no humans are present (desired_bot_count=0),
    # leaving the room empty and phase in WAITING.
    state = GameState()
    state.players["bot-1"] = Bot(
        "bot-1", 10.0, 10.0, strategy=HeuristicBotStrategy(BOT_PROFILES["medium"])
    )
    ticker = _build_ticker(state)  # no strategies → sync_bots evicts the pre-seeded bot

    asyncio.run(ticker._tick(1.0))

    assert state.phase == RoundPhase.WAITING
    assert state.players == {}
    assert state.clock.round_elapsed_seconds == pytest.approx(0.0)


def test_room_ticker_round_score_batch_excludes_bot_scores() -> None:
    state = GameState()
    state.phase = RoundPhase.ACTIVE
    human = Player("human-1", 10.0, 10.0)
    human.score = 5
    bot = Bot(
        "bot-1", 20.0, 20.0, strategy=HeuristicBotStrategy(BOT_PROFILES["medium"])
    )
    bot.score = 7
    state.players = {human.player_id: human, bot.player_id: bot}
    state.clock.round_elapsed_seconds = 60.0
    reporter = RecordingRoundScoreReporter()
    ticker = _build_ticker(
        state,
        round_length_seconds=60.0,
        round_score_reporter=reporter,
    )

    asyncio.run(ticker._tick(0.0))

    assert len(reporter.submissions) == 1
    score_batch = reporter.submissions[0]
    assert score_batch.run_id == "run-123"
    assert [(item.user_id, item.score) for item in score_batch.scores] == [
        ("human-1", 5)
    ]


def test_room_ticker_transitions_round_end_to_countdown_to_next_round() -> None:
    state = GameState()
    state.phase = RoundPhase.ACTIVE
    state.clock.round_elapsed_seconds = 59.5
    player_a = Player("player-a", 10.0, 10.0)
    player_b = Player("player-b", 20.0, 20.0)
    player_a.score = 4
    player_b.score = 2
    state.players = {player_a.player_id: player_a, player_b.player_id: player_b}
    reporter = RecordingRoundScoreReporter()

    ticker = _build_ticker(
        state,
        arena_size=100.0,
        fire_cooldown_seconds=999.0,
        gun_rotation_speed_rad_per_sec=0.0,
        round_length_seconds=60.0,
        round_score_reporter=reporter,
    )

    asyncio.run(ticker._tick(1.0))
    assert state.phase == RoundPhase.ROUND_END
    assert state.phase_remaining_seconds == pytest.approx(3.0)

    asyncio.run(ticker._tick(2.0))
    assert state.phase == RoundPhase.ROUND_END
    assert state.phase_remaining_seconds == pytest.approx(1.0)

    asyncio.run(ticker._tick(1.0))
    assert state.phase == RoundPhase.COUNTDOWN
    assert state.phase_remaining_seconds == pytest.approx(10.0)
    assert state.round == 1

    asyncio.run(ticker._tick(10.0))
    assert state.phase == RoundPhase.ACTIVE
    assert state.phase_remaining_seconds == pytest.approx(0.0)
    assert state.round == 2
    assert player_a.score == 0
    assert player_b.score == 0


def test_zero_spawn_delay_moves_projectile_on_next_tick() -> None:
    state = GameState()
    player = Player("player", 30, 40)
    player.fire_pressed = True
    state.players["player"] = player
    ticker = _build_ticker(state, spawn_delay=0, fire_cooldown_seconds=0)
    asyncio.run(ticker._tick(1 / 60))
    shot = state.projectiles[0]
    x = shot.x
    asyncio.run(ticker._tick(1 / 60))
    assert shot.x > x


def test_hit_blocks_motion_and_fire_and_cooldown_prevents_repeat_penalty() -> None:
    state = GameState()
    player = Player("pilot", 50, 50)
    state.players["pilot"] = player
    ticker = _build_ticker(
        state, fire_cooldown_seconds=0, gun_rotation_speed_rad_per_sec=1
    )
    player.fire_pressed = True
    player.vel_x = 2

    async def simulate() -> None:
        position = player.x
        for tick in range(181):
            if tick in (0, 90, 179, 180):
                state.projectiles.append(
                    Projectile(str(tick), "other", player.x, player.y, 0, 0)
                )
            await ticker._tick(1 / 60)
            if tick == 0:
                position = player.x
                player.accel_x = -1
            if tick < 120:
                assert not state.projectiles
                assert player.x == position
            if tick == 120:
                assert player.gun_angle > 1.99
                assert player.x == position
                assert len(state.projectiles) == 1
                player.fire_pressed = False
                state.projectiles.clear()
            if tick == 121:
                assert player.x < position
            if tick == 179:
                assert not player.snapshot(True).frozen
        assert player.snapshot(True).frozen
        assert player.snapshot(True).hit_count == 4
        assert player.score == -2

    asyncio.run(simulate())


def test_bot_and_human_opponents_have_independent_freeze_cooldowns() -> None:
    state = GameState()
    state.phase = RoundPhase.ACTIVE
    strategy = HeuristicBotStrategy(BOT_PROFILES["medium"])
    bot = Bot("bot-1", 20, 20, strategy=strategy)
    rival = Player("rival", 80, 80)
    pilot = Player("pilot", 20, 80)
    state.players = {p.player_id: p for p in (pilot, bot, rival)}
    ticker = _build_ticker(state, bot_strategies=[strategy])

    async def simulate() -> None:
        for tick in range(241):
            for target, first_hit in ((bot, 0), (rival, 60)):
                if tick - first_hit in (0, 90, 150, 179, 180):
                    state.projectiles.append(
                        Projectile(str(tick), "pilot", target.x, target.y, 0, 0)
                    )
            await ticker._tick(1 / 60)
            # Only the initial impacts and those at the three-second boundary score.
            assert pilot.score == sum(tick >= hit for hit in (0, 60, 180, 240))
            assert pilot.snapshot(True).scoring_hits == pilot.score
            assert bot.score == -sum(tick >= hit for hit in (0, 180))
            assert rival.score == -sum(tick >= hit for hit in (60, 240))
            remaining = max(0.0, 1.0 - (tick % 180) / 120)
            assert bot.snapshot(False).freeze_fraction == pytest.approx(remaining)
            if tick == 120:
                assert bot.snapshot(False).cooldown_seconds == pytest.approx(1)
            if tick == 179:
                assert bot.snapshot(False).cooldown_seconds == pytest.approx(1 / 60)
            assert not pilot.frozen
            assert bot.frozen == (tick < 120 or tick >= 180)
            assert rival.frozen == (60 <= tick < 180 or tick >= 240)

    asyncio.run(simulate())
    assert bot.score == rival.score == -2
    assert pilot.score == 4


def test_same_tick_impacts_only_credit_first_shooter() -> None:
    state = GameState()
    state.phase = RoundPhase.ACTIVE
    first = Player("first", 10, 10)
    second = Player("second", 80, 80)
    target = Player("target", 50, 50)
    state.players = {p.player_id: p for p in (first, second, target)}
    state.projectiles = [
        Projectile(str(i), shooter.player_id, 50, 50, 0, 0)
        for i, shooter in enumerate((first, second))
    ]
    asyncio.run(_build_ticker(state)._tick(1 / 60))
    assert (first.score, second.score, target.score) == (1, 0, -1)
    assert (first.scoring_hits, second.scoring_hits) == (1, 0)
    assert target.hit_count == 2
    assert not state.projectiles
    first.reset_hits()
    assert first.scoring_hits == 0
    target.reset_hits()
    assert target.snapshot(False).cooldown_seconds == 0

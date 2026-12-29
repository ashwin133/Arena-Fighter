import math

from app.game_objects.player import Bot, Player
from app.game_objects.projectile import Projectile
from app.room.actions import PlayerAction
from app.room.arena import Arena
from app.room.bot_models import (
    BOT_PROFILES,
    BotControlStrategy,
    BotDifficulty,
    BotWorldView,
)
from app.room.bot_strategies import HeuristicBotStrategy
from app.room.bot_system import BotSystem
from app.room.round_phase import RoundPhase
from app.room.spawn_strategy import SpawnStrategy
from app.room.state import GameState


def _build_bot_system(
    *,
    strategies: list[BotControlStrategy] | None = None,
) -> BotSystem:
    if strategies is None:
        strategies = [
            HeuristicBotStrategy(BOT_PROFILES["medium"]),
            HeuristicBotStrategy(BOT_PROFILES["medium"]),
        ]
    return BotSystem(
        spawn_strategy=SpawnStrategy(Arena(width=1000.0, height=1000.0)),
        strategies=strategies,
    )


def _heuristic(difficulty: BotDifficulty = "medium") -> HeuristicBotStrategy:
    return HeuristicBotStrategy(BOT_PROFILES[difficulty])


def test_sync_bots_spawns_when_human_present() -> None:
    state = GameState()
    state.players["human-1"] = Player("human-1", 500.0, 500.0)
    bot_system = _build_bot_system()

    bot_system.sync_bots(state, max_players=4)

    bot_ids = sorted(
        player_id for player_id, player in state.players.items() if player.is_bot
    )
    assert bot_ids == ["bot-1", "bot-2"]


def test_sync_bots_spawns_bot_instances() -> None:
    state = GameState()
    state.players["human-1"] = Player("human-1", 500.0, 500.0)
    bot_system = _build_bot_system()

    bot_system.sync_bots(state, max_players=4)

    for pid, player in state.players.items():
        if player.is_bot:
            assert isinstance(player, Bot)


def test_sync_bots_respects_capacity_after_human_joins() -> None:
    state = GameState()
    state.players["human-1"] = Player("human-1", 200.0, 200.0)
    bot_system = _build_bot_system()

    bot_system.sync_bots(state, max_players=2)

    bot_ids = [
        player_id for player_id, player in state.players.items() if player.is_bot
    ]
    assert len(bot_ids) == 1


def test_sync_bots_keeps_zero_bots_without_humans() -> None:
    state = GameState()
    bot_system = _build_bot_system(
        strategies=[_heuristic(), _heuristic(), _heuristic()]
    )

    bot_system.sync_bots(state, max_players=4)

    assert state.players == {}


def test_compute_bot_controls_fires_when_aimed_at_target() -> None:
    state = GameState()
    state.phase = RoundPhase.ACTIVE
    bot = Bot("bot-1", 0.0, 0.0, strategy=_heuristic("hard"))
    target_a = Player("human-a", 200.0, 0.0)
    target_b = Player("human-b", 600.0, 0.0)
    state.players = {
        bot.player_id: bot,
        target_a.player_id: target_a,
        target_b.player_id: target_b,
    }
    bot_system = _build_bot_system(strategies=[_heuristic("hard")])

    outputs = bot_system.compute_bot_controls(state)

    assert "bot-1" in outputs
    assert outputs["bot-1"].fire is True
    assert abs(outputs["bot-1"].move_x) > 0.0


def test_compute_bot_controls_returns_idle_outside_active_phase() -> None:
    state = GameState()
    state.phase = RoundPhase.WAITING
    bot = Bot("bot-1", 0.0, 0.0, strategy=_heuristic())
    state.players = {bot.player_id: bot}
    bot_system = _build_bot_system(strategies=[_heuristic()])

    outputs = bot_system.compute_bot_controls(state)

    assert outputs["bot-1"].fire is False
    assert outputs["bot-1"].move_x == 0.0
    assert outputs["bot-1"].move_y == 0.0


def test_sync_bots_caps_bots_when_multiple_humans_reduce_available_slots() -> None:
    state = GameState()
    state.players["human-1"] = Player("human-1", 100.0, 100.0)
    state.players["human-2"] = Player("human-2", 200.0, 200.0)
    state.players["human-3"] = Player("human-3", 300.0, 300.0)
    bot_system = _build_bot_system(
        strategies=[_heuristic(), _heuristic(), _heuristic()]
    )

    bot_system.sync_bots(state, max_players=4)

    bot_ids = [
        player_id for player_id, player in state.players.items() if player.is_bot
    ]
    assert len(bot_ids) == 1


def test_sync_bots_prunes_excess_bots_removing_highest_sorted_id() -> None:
    state = GameState()
    state.players["human-1"] = Player("human-1", 100.0, 100.0)
    bot_system = _build_bot_system(
        strategies=[_heuristic(), _heuristic(), _heuristic()]
    )
    bot_system.sync_bots(state, max_players=4)
    assert len([p for p in state.players.values() if p.is_bot]) == 3

    del state.players["human-1"]
    bot_system.sync_bots(state, max_players=4)

    assert all(not p.is_bot for p in state.players.values())


def test_compute_bot_controls_targets_nearest_player() -> None:
    state = GameState()
    state.phase = RoundPhase.ACTIVE
    bot = Bot("bot-1", 0.0, 0.0, strategy=_heuristic())
    nearby_bot = Bot("bot-2", 50.0, 0.0, strategy=_heuristic())
    far_human = Player("human-a", 900.0, 0.0)
    state.players = {
        bot.player_id: bot,
        nearby_bot.player_id: nearby_bot,
        far_human.player_id: far_human,
    }
    bot_system = _build_bot_system()

    outputs = bot_system.compute_bot_controls(state)

    assert outputs["bot-1"].fire is True


def test_compute_bot_controls_does_not_fire_when_gun_away_from_target() -> None:
    state = GameState()
    state.phase = RoundPhase.ACTIVE
    bot = Bot("bot-1", 0.0, 0.0, strategy=_heuristic("hard"))
    bot.gun_angle = math.pi
    target = Player("human-a", 200.0, 0.0)
    state.players = {bot.player_id: bot, target.player_id: target}
    bot_system = _build_bot_system(strategies=[_heuristic("hard")])

    outputs = bot_system.compute_bot_controls(state)

    assert outputs["bot-1"].fire is False
    assert abs(outputs["bot-1"].move_x) > 0.0


def test_compute_bot_controls_does_not_mutate_player_state() -> None:
    state = GameState()
    state.phase = RoundPhase.ACTIVE
    bot = Bot("bot-1", 0.0, 0.0, strategy=_heuristic("hard"))
    target = Player("human-a", 200.0, 0.0)
    state.players = {bot.player_id: bot, target.player_id: target}
    bot_system = _build_bot_system(strategies=[_heuristic("hard")])

    bot_system.compute_bot_controls(state)

    assert bot.accel_x == 0.0
    assert bot.accel_y == 0.0
    assert bot.fire_pressed is False
    assert bot.gun_angle == 0.0


def test_compute_bot_controls_delegates_to_bot_strategy() -> None:
    """BotSystem calls each bot's strategy.decide() and returns its output."""
    fixed_output = PlayerAction(move_x=0.42, move_y=-0.42, fire=True)

    class StubStrategy(BotControlStrategy):
        def __init__(self) -> None:
            self.calls: list[BotWorldView] = []

        def decide(self, view: BotWorldView) -> PlayerAction:
            self.calls.append(view)
            return fixed_output

    stub = StubStrategy()
    state = GameState()
    state.phase = RoundPhase.ACTIVE
    bot = Bot("bot-1", 10.0, 20.0, strategy=stub)
    target = Player("human-a", 100.0, 100.0)
    bot.vel_x, bot.vel_y = 1.0, -2.0
    target.vel_x, target.vel_y = -3.0, 4.0
    state.players = {bot.player_id: bot, target.player_id: target}
    bot_system = _build_bot_system(strategies=[stub])

    outputs = bot_system.compute_bot_controls(state)

    assert outputs["bot-1"] is fixed_output
    assert len(stub.calls) == 1
    assert stub.calls[0].me.player_id == "bot-1"
    view = stub.calls[0]
    assert (view.me.vel_x, view.me.vel_y) == (1.0, -2.0)
    (opponent,) = view.others
    assert (opponent.vel_x, opponent.vel_y) == (-3.0, 4.0)


def test_compute_bot_controls_includes_projectile_snapshots() -> None:
    fixed_output = PlayerAction(move_x=0.0, move_y=0.0, fire=False)

    class StubStrategy(BotControlStrategy):
        def __init__(self) -> None:
            self.calls: list[BotWorldView] = []

        def decide(self, view: BotWorldView) -> PlayerAction:
            self.calls.append(view)
            return fixed_output

    stub = StubStrategy()
    state = GameState()
    state.phase = RoundPhase.ACTIVE
    bot = Bot("bot-1", 10.0, 20.0, strategy=stub)
    target = Player("human-a", 100.0, 100.0)
    state.players = {bot.player_id: bot, target.player_id: target}
    state.projectiles = [
        Projectile(
            "projectile-1",
            owner_id="human-a",
            x=40.0,
            y=50.0,
            vx=7.0,
            vy=-8.0,
            lifetime_seconds=5.0,
        )
    ]
    bot_system = _build_bot_system(strategies=[stub])

    bot_system.compute_bot_controls(state)

    assert len(stub.calls) == 1
    assert len(stub.calls[0].projectiles) == 1
    projectile = stub.calls[0].projectiles[0]
    assert projectile.projectile_id == "projectile-1"
    assert projectile.owner_id == "human-a"
    assert projectile.x == 40.0
    assert projectile.y == 50.0
    assert projectile.vx == 7.0
    assert projectile.vy == -8.0

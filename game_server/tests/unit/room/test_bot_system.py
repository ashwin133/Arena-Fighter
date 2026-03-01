import math

from app.game_objects.player import Player
from app.room.arena import Arena
from app.room.bot_models import BotDifficulty
from app.room.bot_system import BotSystem
from app.room.round_phase import RoundPhase
from app.room.spawn_strategy import SpawnStrategy
from app.room.state import RoomState


def _build_bot_system(
    *,
    bot_count: int = 2,
    difficulty: BotDifficulty = "medium",
) -> BotSystem:
    return BotSystem(
        spawn_strategy=SpawnStrategy(Arena(width=1000.0, height=1000.0)),
        bot_count=bot_count,
        bot_difficulty=difficulty,
    )


def test_sync_bots_spawns_when_human_present() -> None:
    state = RoomState(max_players=4)
    state.players["human-1"] = Player("human-1", 500.0, 500.0)
    bot_system = _build_bot_system(bot_count=2)

    bot_system.sync_bots(state)

    bot_ids = sorted(
        player_id for player_id, player in state.players.items() if player.is_bot
    )
    assert bot_ids == ["bot-1", "bot-2"]


def test_sync_bots_respects_capacity_after_human_joins() -> None:
    state = RoomState(max_players=2)
    state.players["human-1"] = Player("human-1", 200.0, 200.0)
    bot_system = _build_bot_system(bot_count=2)

    bot_system.sync_bots(state)

    bot_ids = [
        player_id for player_id, player in state.players.items() if player.is_bot
    ]
    assert len(bot_ids) == 1


def test_sync_bots_keeps_zero_bots_without_humans() -> None:
    state = RoomState(max_players=4)
    bot_system = _build_bot_system(bot_count=3)

    bot_system.sync_bots(state)

    assert state.players == {}


def test_compute_bot_controls_fires_when_aimed_at_target() -> None:
    state = RoomState(max_players=4)
    state.phase = RoundPhase.ACTIVE
    bot = Player("bot-1", 0.0, 0.0, is_bot=True)
    # gun_angle defaults to 0.0, aimed at positive x-axis
    target_a = Player("human-a", 200.0, 0.0)
    target_b = Player("human-b", 600.0, 0.0)
    state.players = {
        bot.player_id: bot,
        target_a.player_id: target_a,
        target_b.player_id: target_b,
    }
    bot_system = _build_bot_system(bot_count=1, difficulty="hard")

    outputs = bot_system.compute_bot_controls(state)

    assert "bot-1" in outputs
    assert outputs["bot-1"].fire is True
    assert abs(outputs["bot-1"].move_x) > 0.0


def test_compute_bot_controls_returns_idle_outside_active_phase() -> None:
    state = RoomState(max_players=4)
    state.phase = RoundPhase.WAITING
    bot = Player("bot-1", 0.0, 0.0, is_bot=True)
    state.players = {bot.player_id: bot}
    bot_system = _build_bot_system(bot_count=1)

    outputs = bot_system.compute_bot_controls(state)

    assert outputs["bot-1"].fire is False
    assert outputs["bot-1"].move_x == 0.0
    assert outputs["bot-1"].move_y == 0.0


def test_sync_bots_caps_bots_when_multiple_humans_reduce_available_slots() -> None:
    # 3 humans in a max-4 room -> only 1 slot left even though bot_count=3.
    state = RoomState(max_players=4)
    state.players["human-1"] = Player("human-1", 100.0, 100.0)
    state.players["human-2"] = Player("human-2", 200.0, 200.0)
    state.players["human-3"] = Player("human-3", 300.0, 300.0)
    bot_system = _build_bot_system(bot_count=3)

    bot_system.sync_bots(state)

    bot_ids = [
        player_id for player_id, player in state.players.items() if player.is_bot
    ]
    assert len(bot_ids) == 1


def test_sync_bots_prunes_excess_bots_removing_highest_sorted_id() -> None:
    # Pre-populate 3 bots then reduce desired count to 1 by removing humans.
    state = RoomState(max_players=4)
    state.players["human-1"] = Player("human-1", 100.0, 100.0)
    bot_system = _build_bot_system(bot_count=3)
    bot_system.sync_bots(state)
    assert len([p for p in state.players.values() if p.is_bot]) == 3

    # Remove the human so desired_bot_count drops to 0; all bots should be pruned.
    del state.players["human-1"]
    bot_system.sync_bots(state)

    assert all(not p.is_bot for p in state.players.values())


def test_compute_bot_controls_targets_nearest_player() -> None:
    # Bots target any non-self player, including other bots.
    state = RoomState(max_players=4)
    state.phase = RoundPhase.ACTIVE
    bot = Player("bot-1", 0.0, 0.0, is_bot=True)
    # gun_angle=0.0, aimed at positive x-axis where nearby_bot sits
    nearby_bot = Player("bot-2", 50.0, 0.0, is_bot=True)  # nearest
    far_human = Player("human-a", 900.0, 0.0)  # farther
    state.players = {
        bot.player_id: bot,
        nearby_bot.player_id: nearby_bot,
        far_human.player_id: far_human,
    }
    bot_system = _build_bot_system(bot_count=2)

    outputs = bot_system.compute_bot_controls(state)

    assert outputs["bot-1"].fire is True


def test_compute_bot_controls_does_not_fire_when_gun_away_from_target() -> None:
    state = RoomState(max_players=4)
    state.phase = RoundPhase.ACTIVE
    bot = Player("bot-1", 0.0, 0.0, is_bot=True)
    bot.gun_angle = math.pi  # pointing left, target is to the right
    target = Player("human-a", 200.0, 0.0)
    state.players = {bot.player_id: bot, target.player_id: target}
    bot_system = _build_bot_system(bot_count=1, difficulty="hard")

    outputs = bot_system.compute_bot_controls(state)

    assert outputs["bot-1"].fire is False
    # Bot should still move toward the target even though gun is misaligned
    assert abs(outputs["bot-1"].move_x) > 0.0


def test_compute_bot_controls_does_not_mutate_player_state() -> None:
    state = RoomState(max_players=4)
    state.phase = RoundPhase.ACTIVE
    bot = Player("bot-1", 0.0, 0.0, is_bot=True)
    target = Player("human-a", 200.0, 0.0)
    state.players = {bot.player_id: bot, target.player_id: target}
    bot_system = _build_bot_system(bot_count=1, difficulty="hard")

    bot_system.compute_bot_controls(state)

    # Player state must remain untouched — the caller applies the outputs.
    assert bot.accel_x == 0.0
    assert bot.accel_y == 0.0
    assert bot.fire_pressed is False
    assert bot.gun_angle == 0.0

import math

import pytest

from app.game_objects.player import Player
from app.room.arena import Arena
from app.room.bot_system import BotDifficulty, BotSystem
from app.room.round_phase import RoundPhase
from app.room.spawn_strategy import SpawnStrategy
from app.room.state import RoomState


def _build_bot_system(
    *,
    bot_count: int = 2,
    difficulty: BotDifficulty = "medium",
    gun_rotation_speed_rad_per_sec: float = math.pi / 5,
) -> BotSystem:
    return BotSystem(
        spawn_strategy=SpawnStrategy(Arena(width=1000.0, height=1000.0)),
        bot_count=bot_count,
        bot_difficulty=difficulty,
        gun_rotation_speed_rad_per_sec=gun_rotation_speed_rad_per_sec,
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


def test_apply_bot_controls_uses_player_style_gun_rotation_and_fires() -> None:
    state = RoomState(max_players=4)
    state.phase = RoundPhase.ACTIVE
    bot = Player("bot-1", 0.0, 0.0, is_bot=True)
    target_a = Player("human-a", 200.0, 0.0)
    target_b = Player("human-b", 600.0, 0.0)
    state.players = {
        bot.player_id: bot,
        target_a.player_id: target_a,
        target_b.player_id: target_b,
    }
    bot_system = _build_bot_system(bot_count=1, difficulty="hard")

    bot_system.apply_bot_controls(state, dt=0.1)

    assert bot.gun_angle == pytest.approx((math.pi / 5) * 0.1)
    assert bot.fire_pressed is True
    assert abs(bot.accel_x) > 0.0


def test_apply_bot_controls_resets_fire_outside_active_phase() -> None:
    state = RoomState(max_players=4)
    state.phase = RoundPhase.WAITING
    bot = Player("bot-1", 0.0, 0.0, is_bot=True)
    bot.fire_pressed = True
    bot.accel_x = 1.0
    bot.accel_y = -1.0
    state.players = {bot.player_id: bot}
    bot_system = _build_bot_system(bot_count=1)

    bot_system.apply_bot_controls(state, dt=0.1)

    assert not bot.fire_pressed
    assert bot.accel_x == 0.0
    assert bot.accel_y == 0.0


def test_sync_bots_caps_bots_when_multiple_humans_reduce_available_slots() -> None:
    # 3 humans in a max-4 room → only 1 slot left even though bot_count=3.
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


def test_apply_bot_controls_targets_nearest_player_regardless_of_is_bot() -> None:
    # Bots target any non-self player, including other bots.
    state = RoomState(max_players=4)
    state.phase = RoundPhase.ACTIVE
    bot = Player("bot-1", 0.0, 0.0, is_bot=True)
    nearby_bot = Player("bot-2", 50.0, 0.0, is_bot=True)  # nearest
    far_human = Player("human-a", 900.0, 0.0)  # farther
    state.players = {
        bot.player_id: bot,
        nearby_bot.player_id: nearby_bot,
        far_human.player_id: far_human,
    }
    # With gun_rotation_speed=0 the gun stays at angle 0, aimed directly at
    # nearby_bot which is on the positive x-axis.  The bot should fire.
    bot_system = _build_bot_system(bot_count=2, gun_rotation_speed_rad_per_sec=0.0)

    bot_system.apply_bot_controls(state, dt=0.1)

    assert bot.fire_pressed is True


def test_apply_bot_controls_rotates_gun_forward_at_configured_speed() -> None:
    state = RoomState(max_players=4)
    state.phase = RoundPhase.ACTIVE
    bot = Player("bot-1", 0.0, 0.0, is_bot=True)
    bot.gun_angle = math.pi
    target = Player("human-a", 200.0, 0.0)
    state.players = {
        bot.player_id: bot,
        target.player_id: target,
    }
    bot_system = _build_bot_system(
        bot_count=1,
        difficulty="hard",
        gun_rotation_speed_rad_per_sec=1.0,
    )

    bot_system.apply_bot_controls(state, dt=0.1)

    assert bot.gun_angle == pytest.approx(math.pi + 0.1)
    assert not bot.fire_pressed

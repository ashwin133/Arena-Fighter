import asyncio
from unittest.mock import AsyncMock

import pytest
from fastapi import WebSocket

from app.game_objects.player import Bot
from app.game_objects.room import GameRoom, RoomFullError
from app.protocol import InputMessage
from app.receivers import PlayerEventReceiver
from app.room.arena import Arena
from app.room.bot_models import BOT_PROFILES
from app.room.bot_strategies import HeuristicBotStrategy
from app.room.config import CombatConfig, MovementConfig, RoundConfig
from app.room.round_phase import RoundPhase
from tests.conftest import WebsocketCallable


def test_register_creates_player_and_receiver(
    make_websocket: WebsocketCallable,
) -> None:
    room = GameRoom(
        tick_hz=60,
        snapshot_hz=20,
        arena=Arena(width=100.0, height=100.0),
        movement_config=MovementConfig(player_speed=10.0, air_resistance=0.0),
        combat_config=CombatConfig(
            gun_rotation_speed_rad_per_sec=0.0,
            fire_cooldown_seconds=1.0,
            projectile_speed=10.0,
            projectile_radius=2.0,
            player_radius=5.0,
        ),
        round_config=RoundConfig(round_length_seconds=60.0),
    )
    websocket: WebSocket = make_websocket()
    receiver = asyncio.run(room.register("run-1", "player", websocket))

    assert isinstance(receiver, PlayerEventReceiver)
    assert room._session.run_id == "run-1"
    assert "player" in room._state.players


def test_update_input_changes_player_state(
    make_websocket: WebsocketCallable,
) -> None:
    room = GameRoom(
        tick_hz=60,
        snapshot_hz=20,
        arena=Arena(width=100.0, height=100.0),
        movement_config=MovementConfig(player_speed=10.0, air_resistance=0.0),
        combat_config=CombatConfig(
            gun_rotation_speed_rad_per_sec=0.0,
            fire_cooldown_seconds=1.0,
            projectile_speed=10.0,
            projectile_radius=2.0,
            player_radius=5.0,
        ),
        round_config=RoundConfig(round_length_seconds=60.0),
    )
    websocket: WebSocket = make_websocket()
    asyncio.run(room.register("run-1", "player", websocket))
    asyncio.run(
        room.update_input(
            "player",
            InputMessage(type="input", seq=1, move={"x": 1.0, "y": 0.0}, fire=False),
        )
    )

    # A late packet cannot replace a newer action.
    asyncio.run(
        room.update_input(
            "player",
            InputMessage(type="input", seq=0, move={"x": 0.0, "y": 1.0}, fire=True),
        )
    )
    player = room._state.players["player"]
    assert not player.fire_pressed
    assert player.accel_x == 1.0
    assert player.accel_y == 0.0


def test_unregister_resets_room_when_empty(
    make_websocket: WebsocketCallable,
) -> None:
    room = GameRoom(
        tick_hz=60,
        snapshot_hz=20,
        arena=Arena(width=100.0, height=100.0),
        movement_config=MovementConfig(player_speed=10.0, air_resistance=0.0),
        combat_config=CombatConfig(
            gun_rotation_speed_rad_per_sec=0.0,
            fire_cooldown_seconds=1.0,
            projectile_speed=10.0,
            projectile_radius=2.0,
            player_radius=5.0,
        ),
        round_config=RoundConfig(round_length_seconds=60.0),
    )
    websocket: WebSocket = make_websocket()
    asyncio.run(room.register("run-1", "player", websocket))
    asyncio.run(room.unregister("player"))

    assert room._session.run_id is None
    assert room._state.players == {}


def test_register_replaces_existing_player_connection(
    make_websocket: WebsocketCallable,
) -> None:
    room = GameRoom(
        tick_hz=60,
        snapshot_hz=20,
        arena=Arena(width=100.0, height=100.0),
        movement_config=MovementConfig(player_speed=10.0, air_resistance=0.0),
        combat_config=CombatConfig(
            gun_rotation_speed_rad_per_sec=0.0,
            fire_cooldown_seconds=1.0,
            projectile_speed=10.0,
            projectile_radius=2.0,
            player_radius=5.0,
        ),
        round_config=RoundConfig(round_length_seconds=60.0),
    )
    websocket_a: WebSocket = make_websocket()
    websocket_b: WebSocket = make_websocket()
    asyncio.run(room.register("run-1", "player", websocket_a))

    player = room._state.players["player"]
    room._session.last_seq["player"] = 99
    player.accel_x = 1.0
    player.accel_y = -1.0
    player.fire_pressed = True

    asyncio.run(room.register("run-1", "player", websocket_b))

    assert room._session.connections["player"] is websocket_b
    close_method = websocket_a.close
    assert isinstance(close_method, AsyncMock)
    close_method.assert_awaited_once()
    assert room._session.last_seq["player"] == 0
    assert player.accel_x == 0.0
    assert player.accel_y == 0.0
    assert not player.fire_pressed


def test_unregister_ignores_stale_websocket(
    make_websocket: WebsocketCallable,
) -> None:
    room = GameRoom(
        tick_hz=60,
        snapshot_hz=20,
        arena=Arena(width=100.0, height=100.0),
        movement_config=MovementConfig(player_speed=10.0, air_resistance=0.0),
        combat_config=CombatConfig(
            gun_rotation_speed_rad_per_sec=0.0,
            fire_cooldown_seconds=1.0,
            projectile_speed=10.0,
            projectile_radius=2.0,
            player_radius=5.0,
        ),
        round_config=RoundConfig(round_length_seconds=60.0),
    )
    websocket_a: WebSocket = make_websocket()
    websocket_b: WebSocket = make_websocket()
    asyncio.run(room.register("run-1", "player", websocket_a))
    asyncio.run(room.register("run-1", "player", websocket_b))

    asyncio.run(room.unregister("player", websocket_a))
    assert "player" in room._state.players
    assert room._session.connections["player"] is websocket_b

    asyncio.run(room.unregister("player", websocket_b))
    assert room._state.players == {}


def test_build_snapshot_for_includes_combat_payload(
    make_websocket: WebsocketCallable,
) -> None:
    room = GameRoom(
        tick_hz=60,
        snapshot_hz=20,
        arena=Arena(width=100.0, height=100.0),
        movement_config=MovementConfig(player_speed=10.0, air_resistance=0.0),
        combat_config=CombatConfig(
            gun_rotation_speed_rad_per_sec=0.0,
            fire_cooldown_seconds=1.0,
            projectile_speed=10.0,
            projectile_radius=2.0,
            player_radius=5.0,
            gun_barrel_length=8.0,
        ),
        round_config=RoundConfig(round_length_seconds=60.0),
    )
    websocket: WebSocket = make_websocket()
    asyncio.run(room.register("run-1", "player", websocket))

    payload = asyncio.run(room.build_snapshot_for("player"))

    assert payload["round"] == 1
    assert payload["phase"] == RoundPhase.WAITING
    assert payload["phase_remaining_seconds"] == 0.0
    assert payload["last_completed_round"] is None
    assert payload["last_round_top_players"] == []
    assert payload["elapsed_seconds"] == 0.0
    assert payload["round_elapsed_seconds"] == 0.0
    assert payload["combat"] == {
        "player_radius": 5.0,
        "gun_barrel_length": 8.0,
        "projectile_radius": 2.0,
    }


def test_register_rejects_new_player_when_room_is_full(
    make_websocket: WebsocketCallable,
) -> None:
    room = GameRoom(
        tick_hz=60,
        snapshot_hz=20,
        arena=Arena(width=100.0, height=100.0),
        movement_config=MovementConfig(player_speed=10.0, air_resistance=0.0),
        combat_config=CombatConfig(
            gun_rotation_speed_rad_per_sec=0.0,
            fire_cooldown_seconds=1.0,
            projectile_speed=10.0,
            projectile_radius=2.0,
            player_radius=5.0,
        ),
        round_config=RoundConfig(round_length_seconds=60.0),
        max_players=1,
    )
    websocket_a: WebSocket = make_websocket()
    websocket_b: WebSocket = make_websocket()
    asyncio.run(room.register("run-1", "player-a", websocket_a))

    with pytest.raises(RoomFullError):
        asyncio.run(room.register("run-1", "player-b", websocket_b))


def test_register_evicts_bot_when_human_joins_full_room(
    make_websocket: WebsocketCallable,
) -> None:
    room = GameRoom(
        tick_hz=60,
        snapshot_hz=20,
        arena=Arena(width=100.0, height=100.0),
        movement_config=MovementConfig(player_speed=10.0, air_resistance=0.0),
        combat_config=CombatConfig(
            gun_rotation_speed_rad_per_sec=0.0,
            fire_cooldown_seconds=1.0,
            projectile_speed=10.0,
            projectile_radius=2.0,
            player_radius=5.0,
        ),
        round_config=RoundConfig(round_length_seconds=60.0),
        max_players=1,
    )
    room._state.players["bot-1"] = Bot(
        "bot-1", 10.0, 10.0, strategy=HeuristicBotStrategy(BOT_PROFILES["medium"])
    )
    websocket: WebSocket = make_websocket()

    asyncio.run(room.register("run-1", "player-a", websocket))

    assert "bot-1" not in room._state.players
    assert "player-a" in room._state.players


def test_evict_one_bot_removes_highest_sorted_bot_id(
    make_websocket: WebsocketCallable,
) -> None:
    room = GameRoom(
        tick_hz=60,
        snapshot_hz=20,
        arena=Arena(width=100.0, height=100.0),
        movement_config=MovementConfig(player_speed=10.0, air_resistance=0.0),
        combat_config=CombatConfig(
            gun_rotation_speed_rad_per_sec=0.0,
            fire_cooldown_seconds=1.0,
            projectile_speed=10.0,
            projectile_radius=2.0,
            player_radius=5.0,
        ),
        round_config=RoundConfig(round_length_seconds=60.0),
        max_players=2,
    )
    room._state.players["bot-1"] = Bot(
        "bot-1", 10.0, 10.0, strategy=HeuristicBotStrategy(BOT_PROFILES["medium"])
    )
    room._state.players["bot-2"] = Bot(
        "bot-2", 20.0, 20.0, strategy=HeuristicBotStrategy(BOT_PROFILES["medium"])
    )
    websocket: WebSocket = make_websocket()

    asyncio.run(room.register("run-1", "player-a", websocket))

    # "bot-2" is the highest sorted bot id; it must be evicted to admit the human.
    # "bot-1" remains because only one eviction is needed to free a slot.
    assert "bot-2" not in room._state.players
    assert "bot-1" in room._state.players
    assert "player-a" in room._state.players

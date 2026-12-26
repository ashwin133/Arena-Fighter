import asyncio

from fastapi import WebSocket

from app.game_objects.player import Player
from app.room.config import CombatConfig
from app.room.round_phase import RoundPhase
from app.room.round_standings import RoundStanding
from app.room.session import RoomSession
from app.room.snapshots import RoomSnapshotBroadcaster
from tests.conftest import WebsocketCallable


def _combat_config() -> CombatConfig:
    return CombatConfig(
        gun_rotation_speed_rad_per_sec=1.0,
        fire_cooldown_seconds=0.5,
        projectile_speed=100.0,
        projectile_radius=3.0,
        player_radius=10.0,
        gun_barrel_length=14.0,
    )


def test_build_snapshots_includes_you(
    make_websocket: WebsocketCallable,
) -> None:
    session = RoomSession()
    state = session.game
    state.tick = 7
    session.run_id = "lobby-1"
    session.max_players = 4
    state.phase = RoundPhase.COUNTDOWN
    state.phase_remaining_seconds = 9.0
    state.last_completed_round = 1
    state.last_round_top_players = [
        RoundStanding(rank=1, player_id="player-a", score=10)
    ]
    state.clock.elapsed_seconds = 12.7
    state.clock.round_elapsed_seconds = 3.7
    player_a = Player("player-a", 1.0, 2.0)
    player_b = Player("player-b", 3.0, 4.0)
    state.players = {player_a.player_id: player_a, player_b.player_id: player_b}
    ws_a: WebSocket = make_websocket()
    ws_b: WebSocket = make_websocket()
    session.connections = {player_a.player_id: ws_a, player_b.player_id: ws_b}

    broadcaster = RoomSnapshotBroadcaster(
        session,
        snapshot_hz=20,
        combat_config=_combat_config(),
    )
    payloads = asyncio.run(broadcaster._build_snapshots())

    assert len(payloads) == 2
    for player_id, websocket, payload in payloads:
        assert payload["type"] == "snapshot"
        assert payload["tick"] == 7
        assert payload["round"] == 1
        assert payload["phase"] == "countdown"
        assert payload["phase_remaining_seconds"] == 9.0
        assert payload["lobby_id"] == "lobby-1"
        assert payload["max_players"] == 4
        assert payload["last_completed_round"] == 1
        assert payload["last_round_top_players"] == [
            {"rank": 1, "id": "player-a", "score": 10}
        ]
        assert payload["elapsed_seconds"] == 12.7
        assert payload["round_elapsed_seconds"] == 3.7
        assert websocket in (ws_a, ws_b)
        you = payload["you"]
        assert you is not None
        assert you["id"] == player_id
        assert you["is_you"] is True
        assert you["gun_angle"] == 0.0
        assert you["score"] == 0
        assert len(payload["players"]) == 2
        assert payload["projectiles"] == []


def test_broadcast_removes_stale_players(
    make_websocket: WebsocketCallable,
) -> None:
    session = RoomSession()
    state = session.game
    run_id: str | None = "run-1"
    session.run_id = run_id
    state.tick = 3
    player = Player("player", 0.0, 0.0)
    state.players = {player.player_id: player}
    stale_socket: WebSocket = make_websocket(
        send_json_side_effect=RuntimeError("send failed")
    )
    session.connections = {player.player_id: stale_socket}

    broadcaster = RoomSnapshotBroadcaster(
        session,
        snapshot_hz=20,
        combat_config=_combat_config(),
    )
    payloads = [("player", session.connections["player"], {"type": "snapshot"})]
    asyncio.run(broadcaster._broadcast(payloads))

    assert state.players == {}
    assert session.connections == {}
    assert state.tick == 0
    assert state.projectiles == []


def test_broadcast_ignores_stale_socket_after_replacement(
    make_websocket: WebsocketCallable,
) -> None:
    session = RoomSession()
    state = session.game
    run_id: str | None = "run-1"
    session.run_id = run_id
    state.tick = 3
    player = Player("player", 0.0, 0.0)
    state.players = {player.player_id: player}

    stale_socket: WebSocket = make_websocket(
        send_json_side_effect=RuntimeError("send failed")
    )
    fresh_socket: WebSocket = make_websocket()
    session.connections = {player.player_id: fresh_socket}

    broadcaster = RoomSnapshotBroadcaster(
        session,
        snapshot_hz=20,
        combat_config=_combat_config(),
    )
    payloads = [("player", stale_socket, {"type": "snapshot"})]
    asyncio.run(broadcaster._broadcast(payloads))

    assert state.players == {player.player_id: player}
    assert session.connections == {player.player_id: fresh_socket}
    assert session.run_id == run_id


def test_build_snapshots_includes_combat_payload(
    make_websocket: WebsocketCallable,
) -> None:
    session = RoomSession()
    state = session.game
    player = Player("player", 1.0, 2.0)
    state.players = {player.player_id: player}
    ws: WebSocket = make_websocket()
    session.connections = {player.player_id: ws}

    broadcaster = RoomSnapshotBroadcaster(
        session,
        snapshot_hz=20,
        combat_config=_combat_config(),
    )
    payloads = asyncio.run(broadcaster._build_snapshots())

    assert len(payloads) == 1
    payload = payloads[0][2]
    assert payload["combat"] == {
        "player_radius": 10.0,
        "gun_barrel_length": 14.0,
        "projectile_radius": 3.0,
    }

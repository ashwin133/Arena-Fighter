import asyncio

from fastapi import WebSocket

from app.game_objects.player import Player
from app.room.snapshots import RoomSnapshotBroadcaster
from app.room.state import RoomState
from tests.conftest import WebsocketCallable


def test_build_snapshots_includes_you(
    make_websocket: WebsocketCallable,
) -> None:
    state = RoomState()
    state.tick = 7
    player_a = Player("player-a", 1.0, 2.0)
    player_b = Player("player-b", 3.0, 4.0)
    state.players = {player_a.player_id: player_a, player_b.player_id: player_b}
    ws_a: WebSocket = make_websocket()
    ws_b: WebSocket = make_websocket()
    state.connections = {player_a.player_id: ws_a, player_b.player_id: ws_b}

    broadcaster = RoomSnapshotBroadcaster(state, snapshot_hz=20)
    payloads = asyncio.run(broadcaster._build_snapshots())

    assert len(payloads) == 2
    for player_id, websocket, payload in payloads:
        assert payload["type"] == "snapshot"
        assert payload["tick"] == 7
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
    state = RoomState()
    run_id: str | None = "run-1"
    state.run_id = run_id
    state.tick = 3
    player = Player("player", 0.0, 0.0)
    state.players = {player.player_id: player}
    stale_socket: WebSocket = make_websocket(
        send_json_side_effect=RuntimeError("send failed")
    )
    state.connections = {player.player_id: stale_socket}

    broadcaster = RoomSnapshotBroadcaster(state, snapshot_hz=20)
    payloads = [("player", state.connections["player"], {"type": "snapshot"})]
    asyncio.run(broadcaster._broadcast(payloads))

    assert state.players == {}
    assert state.connections == {}
    assert state.tick == 0
    assert state.projectiles == []

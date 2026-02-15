from app.game_objects.player import Player
from app.room.state import RoomState


def _make_run_id() -> str | None:
    return "run-1"


def test_room_state_reset_when_empty() -> None:
    state = RoomState()
    state.run_id = _make_run_id()
    state.tick = 5
    state.round = 3
    state.clock.elapsed_seconds = 4.0
    state.clock.round_elapsed_seconds = 12.0
    state.projectile_ids.next_id()
    state.projectile_ids.next_id()
    state.players["player"] = Player("player", 0.0, 0.0)

    assert state.reset_if_empty() is False
    assert state.run_id == "run-1"
    assert state.tick == 5
    assert state.round == 3

    state.players.clear()
    assert state.reset_if_empty() is True
    assert state.tick == 0
    assert state.round == 1
    assert state.clock.elapsed_seconds == 0.0
    assert state.clock.round_elapsed_seconds == 0.0
    assert state.projectile_ids.next_id() == "projectile-1"

from app.game_objects.player import Player
from app.room.round_phase import RoundPhase
from app.room.round_standings import RoundStanding
from app.room.state import RoomState


def _make_run_id() -> str | None:
    return "run-1"


def test_room_state_reset_when_empty() -> None:
    state = RoomState()
    state.run_id = _make_run_id()
    state.tick = 5
    state.round = 3
    state.phase = RoundPhase.COUNTDOWN
    state.phase_remaining_seconds = 2.5
    state.last_completed_round = 2
    state.last_round_top_players = [
        RoundStanding(rank=1, player_id="player-a", score=5)
    ]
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
    assert state.phase == RoundPhase.WAITING
    assert state.phase_remaining_seconds == 0.0
    assert isinstance(state.last_completed_round, type(None))
    assert state.last_round_top_players == []
    assert state.clock.elapsed_seconds == 0.0
    assert state.clock.round_elapsed_seconds == 0.0
    assert state.projectile_ids.next_id() == "projectile-1"

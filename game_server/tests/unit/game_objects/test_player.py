from app.game_objects.player import Player
from app.protocol import InputMessage
from app.room.arena import Arena


def test_apply_input_and_step_clamps() -> None:
    player = Player("player-1", 0.0, 0.0)
    player.apply_input(
        InputMessage(type="input", seq=1, move={"x": 2.0, "y": 0.0}, fire=False)
    )
    assert player.accel_x == 1.0
    assert player.accel_y == 0.0

    player.apply_input(
        InputMessage(type="input", seq=0, move={"x": 0.0, "y": 1.0}, fire=True)
    )
    assert player.accel_x == 1.0
    assert player.accel_y == 0.0

    player.step(
        dt=1.0,
        accel_scale=10.0,
        arena=Arena(width=5.0, height=5.0),
        air_resistance=0.0,
    )
    assert player.x == 5.0
    assert player.y == 0.0


def test_snapshot_marks_player() -> None:
    player = Player("player-2", 1.0, 2.0)
    snapshot = player.snapshot(is_you=True)
    assert snapshot.id == "player-2"
    assert snapshot.is_you is True
    assert snapshot.gun_angle == 0.0
    assert snapshot.score == 0

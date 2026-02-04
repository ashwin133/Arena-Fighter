from app.game_objects.player import Player
from app.room.arena import Arena


def test_apply_input_and_step_clamps() -> None:
    player = Player("player-1", 0.0, 0.0)
    player.apply_input(2.0, 0.0, seq=1)
    assert player.accel_x == 1.0
    assert player.accel_y == 0.0

    player.apply_input(0.0, 1.0, seq=0)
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

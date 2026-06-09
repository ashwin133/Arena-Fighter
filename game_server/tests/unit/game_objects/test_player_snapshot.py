from app.game_objects.player import Player


def test_player_snapshot_includes_velocity():
    player = Player("player-1", 10.0, 20.0)
    player.vel_x = 3.0
    player.vel_y = -4.0

    snapshot = player.snapshot(is_you=True)

    assert snapshot.vx == 3.0
    assert snapshot.vy == -4.0

from app.game_objects.projectile import Projectile


def test_snapshot_includes_owner() -> None:
    projectile = Projectile(
        "bullet-1",
        owner_id="player-1",
        x=1.0,
        y=2.0,
        vx=3.0,
        vy=4.0,
    )
    snapshot = projectile.snapshot()

    assert snapshot.id == "bullet-1"
    assert snapshot.owner_id == "player-1"
    assert snapshot.x == 1.0
    assert snapshot.y == 2.0

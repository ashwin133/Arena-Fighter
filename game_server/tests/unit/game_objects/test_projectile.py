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
    assert snapshot.vx == 3.0
    assert snapshot.vy == 4.0


def test_projectile_steps_and_expires() -> None:
    projectile = Projectile(
        "bullet-2",
        owner_id="player-2",
        x=1.0,
        y=2.0,
        vx=3.0,
        vy=-4.0,
        lifetime_seconds=2.0,
    )

    projectile.step(0.5)
    assert projectile.x == 2.5
    assert projectile.y == 0.0
    assert projectile.is_expired() is False

    projectile.step(2.0)
    assert projectile.is_expired() is True


def test_projectile_bounces_within_bounds() -> None:
    projectile = Projectile(
        "bullet-4",
        owner_id="player-4",
        x=11.0,
        y=1.0,
        vx=3.0,
        vy=-2.0,
        lifetime_seconds=5.0,
    )

    projectile.bounce_within_bounds(arena_width=10.0, arena_height=10.0, radius=1.0)

    assert projectile.x == 7.0
    assert projectile.y == 1.0
    assert projectile.vx == -3.0
    assert projectile.vy == -2.0


def test_projectile_respects_spawn_freeze_ticks() -> None:
    projectile = Projectile(
        "bullet-3",
        owner_id="player-3",
        x=1.0,
        y=2.0,
        vx=10.0,
        vy=0.0,
        spawn_freeze_ticks=2,
    )

    projectile.step(1.0)
    assert projectile.x == 1.0
    assert projectile.y == 2.0

    projectile.step(1.0)
    assert projectile.x == 1.0
    assert projectile.y == 2.0

    projectile.step(1.0)
    assert projectile.x == 11.0
    assert projectile.y == 2.0

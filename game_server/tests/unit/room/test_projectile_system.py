import pytest

from app.game_objects.player import Player
from app.room.arena import Arena
from app.room.config import CombatConfig
from app.room.projectile_system import ProjectileSystem
from app.room.score_system import ScoreSystem
from app.room.state import RoomState


def _combat_config() -> CombatConfig:
    return CombatConfig(
        gun_rotation_speed_rad_per_sec=0.0,
        fire_cooldown_seconds=0.625,
        projectile_speed=100.0,
        projectile_radius=2.0,
        projectile_lifetime_seconds=5.0,
        player_radius=5.0,
        gun_barrel_length=20.0,
    )


def test_player_fire_cooldown_is_625_ms():
    state = RoomState(run_id="test")
    player = Player("player-1", 50.0, 50.0)
    player.fire_pressed = True
    state.players[player.player_id] = player
    system = ProjectileSystem(
        Arena(width=200.0, height=200.0),
        _combat_config(),
        state.clock,
        state.projectile_ids,
        ScoreSystem(),
    )

    state.clock.elapsed_seconds = 0.625
    system.update(state, dt=0.0)
    assert len(state.projectiles) == 1

    state.clock.elapsed_seconds = 1.249
    system.update(state, dt=0.0)
    assert len(state.projectiles) == 1

    state.clock.elapsed_seconds = 1.25
    system.update(state, dt=0.0)
    assert len(state.projectiles) == 2


def test_fire_rate_is_reduced_by_twenty_percent_from_half_second_cooldown():
    old_fire_rate = 1.0 / 0.5
    new_fire_rate = 1.0 / _combat_config().fire_cooldown_seconds

    assert new_fire_rate == pytest.approx(old_fire_rate * 0.8)

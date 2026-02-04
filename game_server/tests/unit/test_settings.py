import math

from app.settings import GameServerSettings


def test_settings_include_gun_and_round_defaults() -> None:
    settings = GameServerSettings()

    assert settings.arena.width == 2000.0
    assert settings.arena.height == 2000.0
    assert settings.movement.player_speed == 1000.0
    assert settings.movement.air_resistance == 0.4
    assert settings.combat.gun_rotation_speed_rad_per_sec == math.pi
    assert settings.combat.fire_cooldown_seconds == 1.0
    assert settings.combat.projectile_speed == 1200.0
    assert settings.combat.projectile_radius == 4.0
    assert settings.combat.player_radius == 10.0
    assert settings.round.round_length_seconds == 60.0

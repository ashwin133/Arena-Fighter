import math

from app.settings import GameServerSettings


def test_settings_include_gun_and_round_defaults() -> None:
    settings = GameServerSettings()

    assert settings.gun_rotation_speed_rad_per_sec == math.pi
    assert settings.fire_cooldown_seconds == 1.0
    assert settings.projectile_speed == 1200.0
    assert settings.projectile_radius == 4.0
    assert settings.player_radius == 10.0
    assert settings.round_length_seconds == 60.0

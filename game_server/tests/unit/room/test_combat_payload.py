from app.room.combat_payload import combat_payload_from_config
from app.room.config import CombatConfig


def test_combat_payload_from_config_maps_fields() -> None:
    config = CombatConfig(
        gun_rotation_speed_rad_per_sec=0.5,
        fire_cooldown_seconds=0.25,
        projectile_speed=100.0,
        projectile_radius=3.0,
        player_radius=12.0,
        gun_barrel_length=18.0,
    )

    payload = combat_payload_from_config(config)

    assert payload.player_radius == 12.0
    assert payload.gun_barrel_length == 18.0
    assert payload.projectile_radius == 3.0

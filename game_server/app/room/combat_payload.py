from app.protocol import CombatConfigPayload
from app.room.config import CombatConfig


def combat_payload_from_config(combat_config: CombatConfig) -> CombatConfigPayload:
    """Create a wire payload from combat config for client rendering."""
    return CombatConfigPayload(
        player_radius=combat_config.player_radius,
        gun_barrel_length=combat_config.gun_barrel_length,
        projectile_radius=combat_config.projectile_radius,
    )

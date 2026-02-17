import math
from collections.abc import Iterable

from app.game_objects.player import Player
from app.room.arena import Arena
from app.room.config import CombatConfig, MovementConfig


class PlayerSystem:
    """Update player movement and gun rotation."""

    def __init__(
        self,
        arena: Arena,
        movement_config: MovementConfig,
        combat_config: CombatConfig,
    ) -> None:
        self._arena = arena
        self._movement = movement_config
        self._combat = combat_config

    def step_players(self, players: Iterable[Player], dt: float) -> None:
        """Advance all players for the tick."""
        for player in players:
            self._step_player(player, dt)
            self._rotate_gun(player, dt)

    def _step_player(self, player: Player, dt: float) -> None:
        player.step(
            dt,
            self._movement.player_speed,
            self._arena,
            self._movement.air_resistance,
        )

    def _rotate_gun(self, player: Player, dt: float) -> None:
        if player.is_bot:
            return
        player.gun_angle = (
            player.gun_angle + self._combat.gun_rotation_speed_rad_per_sec * dt
        ) % math.tau

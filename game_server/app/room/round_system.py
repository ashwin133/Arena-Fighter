from app.game_objects.player import Player
from app.room.clock import RoomClock
from app.room.config import RoundConfig
from app.room.projectile_ids import ProjectileIdGenerator
from app.room.round_score_reporter import RoundScoreBatch, RoundScoreItem
from app.room.spawn_strategy import SpawnStrategy
from app.room.state import RoomState


class RoundSystem:
    """Handle round resets and respawns."""

    def __init__(
        self,
        round_config: RoundConfig,
        clock: RoomClock,
        spawn_strategy: SpawnStrategy,
        projectile_ids: ProjectileIdGenerator,
    ) -> None:
        """Store dependencies used for round reset and respawn orchestration."""
        self._config = round_config
        self._clock = clock
        self._spawn_strategy = spawn_strategy
        self._projectile_ids = projectile_ids

    def maybe_reset(self, state: RoomState) -> RoundScoreBatch | None:
        """Reset the round when the timer expires."""
        if self._config.round_length_seconds <= 0.0:
            return None
        if self._clock.round_elapsed_seconds < self._config.round_length_seconds:
            return None

        score_batch = self._build_score_batch(state)
        self._clock.reset_round()
        state.round += 1
        state.projectiles = []
        self._projectile_ids.reset()
        for index, player_id in enumerate(sorted(state.players.keys())):
            spawn_x, spawn_y = self._spawn_strategy.spawn(index)
            self._reset_player(state.players[player_id], spawn_x, spawn_y)
        return score_batch

    @staticmethod
    def _build_score_batch(state: RoomState) -> RoundScoreBatch | None:
        """Build a score report payload for the active run before reset."""
        if state.run_id is None or not state.players:
            return None
        return RoundScoreBatch(
            run_id=state.run_id,
            scores=[
                RoundScoreItem(user_id=player_id, score=state.players[player_id].score)
                for player_id in sorted(state.players.keys())
            ],
        )

    def _reset_player(self, player: Player, x: float, y: float) -> None:
        """Reset a player to spawn state for the next round."""
        player.x = x
        player.y = y
        player.vel_x = 0.0
        player.vel_y = 0.0
        player.accel_x = 0.0
        player.accel_y = 0.0
        player.score = 0
        player.gun_angle = 0.0
        player.last_fire_time = self._clock.elapsed_seconds
        player.fire_pressed = False

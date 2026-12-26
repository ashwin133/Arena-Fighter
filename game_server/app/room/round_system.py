from app.game_objects.player import Player
from app.room.clock import RoomClock
from app.room.config import RoundConfig
from app.room.projectile_ids import ProjectileIdGenerator
from app.room.round_phase import RoundPhase
from app.room.round_score_reporter import RoundScoreBatch, RoundScoreItem
from app.room.round_standings import RoundStanding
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

    def maybe_start_round(self, state: RoomState) -> None:
        """Start a round when waiting and at least one human player is connected."""
        if state.phase != RoundPhase.WAITING:
            return
        if not self._has_human_players(state):
            return
        state.phase = RoundPhase.ACTIVE
        state.phase_remaining_seconds = 0.0
        self._clock.reset_round()

    def step(self, state: RoomState, dt: float) -> RoundScoreBatch | None:
        """Advance round lifecycle transitions for the tick."""
        if state.phase == RoundPhase.ACTIVE:
            return self._maybe_complete_active_round(state)
        if state.phase == RoundPhase.ROUND_END:
            self._advance_intermission_timer(
                state,
                dt=dt,
                next_phase=RoundPhase.COUNTDOWN,
                next_phase_duration=self._config.countdown_seconds,
            )
            return None
        if state.phase == RoundPhase.COUNTDOWN:
            self._advance_countdown(state, dt)
        return None

    def _maybe_complete_active_round(self, state: RoomState) -> RoundScoreBatch | None:
        """Finalize an active round once the configured duration elapses."""
        if not self._is_round_duration_reached():
            return None

        state.phase = RoundPhase.ROUND_END
        state.phase_remaining_seconds = max(0.0, self._config.round_end_ack_seconds)
        state.last_completed_round = state.round
        state.last_round_top_players = self._build_top_players(state)
        return self._build_score_batch(state)

    def _is_round_duration_reached(self) -> bool:
        """Return whether the active round has reached configured duration."""
        if self._config.round_length_seconds <= 0.0:
            return False
        return self._clock.round_elapsed_seconds >= self._config.round_length_seconds

    @staticmethod
    def _build_score_batch(state: RoomState) -> RoundScoreBatch | None:
        """Build a score report payload for the active run before reset."""
        if state.run_id is None or not state.players:
            return None
        human_player_ids = sorted(
            player_id
            for player_id, player in state.players.items()
            if not player.is_bot
        )
        if not human_player_ids:
            return None
        return RoundScoreBatch(
            run_id=state.run_id,
            scores=[
                RoundScoreItem(user_id=player_id, score=state.players[player_id].score)
                for player_id in human_player_ids
            ],
        )

    @staticmethod
    def _build_top_players(state: RoomState) -> list[RoundStanding]:
        """Build top-5 standings for round-end summary messages."""
        ranked_players = sorted(
            state.players.values(),
            key=lambda player: (-player.score, player.player_id),
        )
        return [
            RoundStanding(
                rank=index + 1,
                player_id=player.player_id,
                score=player.score,
            )
            for index, player in enumerate(ranked_players[:5])
        ]

    @staticmethod
    def _advance_intermission_timer(
        state: RoomState,
        dt: float,
        next_phase: RoundPhase,
        next_phase_duration: float,
    ) -> None:
        """Advance an intermission phase timer and switch phases when complete."""
        if state.phase_remaining_seconds > 0.0:
            state.phase_remaining_seconds = max(0.0, state.phase_remaining_seconds - dt)
        if state.phase_remaining_seconds == 0.0:
            state.phase = next_phase
            state.phase_remaining_seconds = max(0.0, next_phase_duration)

    def _advance_countdown(self, state: RoomState, dt: float) -> None:
        """Advance the pre-round countdown and start the next round when done."""
        if state.phase_remaining_seconds > 0.0:
            state.phase_remaining_seconds = max(0.0, state.phase_remaining_seconds - dt)
        if state.phase_remaining_seconds > 0.0:
            return
        if not self._has_human_players(state):
            state.phase = RoundPhase.WAITING
            return

        self._clock.reset_round()
        state.round += 1
        state.phase = RoundPhase.ACTIVE
        state.projectiles = []
        self._projectile_ids.reset()
        for index, player_id in enumerate(sorted(state.players.keys())):
            spawn_x, spawn_y = self._spawn_strategy.spawn(index)
            self._reset_player(state.players[player_id], spawn_x, spawn_y)

    @staticmethod
    def _has_human_players(state: RoomState) -> bool:
        """Return whether this room currently has at least one human player."""
        return any(not player.is_bot for player in state.players.values())

    def _reset_player(self, player: Player, x: float, y: float) -> None:
        """Reset a player to spawn state for the next round."""
        player.x = x
        player.y = y
        player.vel_x = 0.0
        player.vel_y = 0.0
        player.accel_x = 0.0
        player.accel_y = 0.0
        player.score = 0
        player.reset_hits()
        player.gun_angle = 0.0
        player.last_fire_time = self._clock.elapsed_seconds
        player.fire_pressed = False

import math

from app.room.actions import PlayerAction
from app.room.bot_models import (
    BotControlStrategy,
    BotPlayerView,
    BotProfile,
    BotWorldView,
)
from app.room.round_phase import RoundPhase

# Minimum distance to a target before the bot considers them overlapping
_BOT_TARGET_EPSILON = 1e-6
# Angular frequency (radians-per-tick) for the deterministic strafe oscillation
_STRAFE_SIGN_FREQUENCY = 0.11
# Default output when the bot has nothing to do (no movement, no firing)
_IDLE_OUTPUT = PlayerAction(move_x=0.0, move_y=0.0, fire=False)


class HeuristicBotStrategy(BotControlStrategy):
    """Rule-based bot strategy: approach nearest target, strafe, fire when aimed."""

    AIM_ALIGNMENT_TOLERANCE_RADIANS = math.radians(10.0)

    def __init__(self, profile: BotProfile) -> None:
        self._profile = profile

    def decide(self, view: BotWorldView) -> PlayerAction:
        if view.phase is not RoundPhase.ACTIVE:
            return _IDLE_OUTPUT

        target = self._nearest_target(view.me, view.others)
        if target is None:
            return _IDLE_OUTPUT

        return self._compute_controls_for(view.me, target, view.tick)

    # ------------------------------------------------------------------
    # Targeting
    # ------------------------------------------------------------------

    @staticmethod
    def _nearest_target(
        me: BotPlayerView, others: list[BotPlayerView]
    ) -> BotPlayerView | None:
        nearest: BotPlayerView | None = None
        best_dist_sq = math.inf

        for candidate in others:
            dx = candidate.x - me.x
            dy = candidate.y - me.y
            dist_sq = dx * dx + dy * dy
            if dist_sq < best_dist_sq:
                nearest = candidate
                best_dist_sq = dist_sq

        return nearest

    # ------------------------------------------------------------------
    # Control computation
    # ------------------------------------------------------------------

    def _compute_controls_for(
        self, me: BotPlayerView, target: BotPlayerView, tick: int
    ) -> PlayerAction:
        dx = target.x - me.x
        dy = target.y - me.y
        distance = math.hypot(dx, dy)

        if distance <= _BOT_TARGET_EPSILON:
            return _IDLE_OUTPUT

        angle_to_target = math.atan2(dy, dx)
        angle_error = abs(self._angle_delta(me.gun_angle, angle_to_target))

        fire = (
            angle_error <= self.AIM_ALIGNMENT_TOLERANCE_RADIANS
            and distance <= self._profile.max_fire_distance
        )
        move_x, move_y = self._movement_vector(
            dx=dx, dy=dy, distance=distance, tick=tick, player_id=me.player_id
        )
        return PlayerAction(move_x=move_x, move_y=move_y, fire=fire)

    # ------------------------------------------------------------------
    # Movement
    # ------------------------------------------------------------------

    def _movement_vector(
        self,
        *,
        dx: float,
        dy: float,
        distance: float,
        tick: int,
        player_id: str,
    ) -> tuple[float, float]:
        # Unit vector pointing from the bot toward the target
        unit_x = dx / distance
        unit_y = dy / distance
        # Strafe vector: perpendicular to the target direction (rotated 90°).
        # Moving along this axis makes the bot weave side-to-side relative to
        # the target, making it harder to hit.
        strafe_x = -unit_y
        strafe_y = unit_x

        lower = self._profile.preferred_distance - self._profile.distance_band
        upper = self._profile.preferred_distance + self._profile.distance_band

        # Forward/backward: approach if too far, retreat if too close, hold if
        # within the preferred distance band
        if distance > upper:
            forward = 1.0
        elif distance < lower:
            forward = -1.0
        else:
            forward = 0.0

        # Combine forward movement with oscillating strafe to produce a
        # weaving motion while maintaining preferred distance
        strafe_sign = self._deterministic_strafe_sign(tick=tick, player_id=player_id)
        move_x = forward * unit_x + strafe_sign * self._profile.strafe_scale * strafe_x
        move_y = forward * unit_y + strafe_sign * self._profile.strafe_scale * strafe_y

        length = math.hypot(move_x, move_y)
        if length > 1.0:
            move_x /= length
            move_y /= length

        return (
            move_x * self._profile.movement_scale,
            move_y * self._profile.movement_scale,
        )

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _deterministic_strafe_sign(*, tick: int, player_id: str) -> float:
        seed = sum(ord(c) * (i + 1) for i, c in enumerate(player_id))
        wave = math.sin((float(tick) + float(seed)) * _STRAFE_SIGN_FREQUENCY)
        return 1.0 if wave >= 0.0 else -1.0

    @staticmethod
    def _angle_delta(source: float, target: float) -> float:
        return ((target - source + math.pi) % math.tau) - math.pi

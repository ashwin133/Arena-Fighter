"""Observation vector construction for the RL agent.

Layout (max_opponents=N, max_projectiles=K):

  [0..4]                 own state: x, y, gun_angle, vel_x, vel_y (normalized)
  [5..5+5N-1]            per-opponent (5 floats each):
                           rel_dx, rel_dy, distance, angle_to_target, gun_angle
                         Zero-padded if fewer than N opponents.
  [3+5N..3+5N+5K-1]      per-projectile (5 floats each):
                           rel_dx, rel_dy, vel_dx, vel_dy, present
                         Sorted by distance (nearest first), zero-padded.
  [3+5N+5K]              normalized tick (0..1 across max_ticks_per_episode)
  [3+5N+5K+1..+4]        phase one-hot: WAITING, ACTIVE, ROUND_END, COUNTDOWN
"""

import math

import numpy as np

from app.room.round_phase import RoundPhase

OWN_FEATURES = 5
PER_OPPONENT_FEATURES = 5
PER_PROJECTILE_FEATURES = 5
GLOBAL_FEATURES = 1 + 4  # tick + phase one-hot

_PHASE_INDEX: dict[RoundPhase, int] = {
    RoundPhase.WAITING: 0,
    RoundPhase.ACTIVE: 1,
    RoundPhase.ROUND_END: 2,
    RoundPhase.COUNTDOWN: 3,
}


class ObservationBuilder:
    """Build the fixed-size observation vector for ArenaEnv.

    All inputs are in world coordinates; the builder normalises them
    against the arena dimensions and max_ticks_per_episode so the network
    sees values approximately in [-1, 1].
    """

    def __init__(
        self,
        *,
        max_opponents: int,
        max_projectiles: int,
        arena_width: float,
        arena_height: float,
        max_ticks_per_episode: int,
        max_projectile_speed: float,
        max_player_speed: float = 2500.0,
    ) -> None:
        if max_opponents < 0 or max_projectiles < 0:
            raise ValueError("max_opponents and max_projectiles must be non-negative")
        if arena_width <= 0 or arena_height <= 0:
            raise ValueError("arena dimensions must be positive")
        if max_ticks_per_episode <= 0:
            raise ValueError("max_ticks_per_episode must be positive")
        if max_projectile_speed <= 0:
            raise ValueError("max_projectile_speed must be positive")
        if max_player_speed <= 0:
            raise ValueError("max_player_speed must be positive")
        self._max_opponents = max_opponents
        self._max_projectiles = max_projectiles
        self._arena_w = float(arena_width)
        self._arena_h = float(arena_height)
        self._diag = math.hypot(self._arena_w, self._arena_h)
        self._max_ticks = int(max_ticks_per_episode)
        self._max_v = float(max_projectile_speed)
        self._max_player_speed = float(max_player_speed)
        self._obs_dim = (
            OWN_FEATURES
            + max_opponents * PER_OPPONENT_FEATURES
            + max_projectiles * PER_PROJECTILE_FEATURES
            + GLOBAL_FEATURES
        )

    @property
    def obs_dim(self) -> int:
        return self._obs_dim

    def build(
        self,
        *,
        own_x: float,
        own_y: float,
        own_gun_angle: float,
        own_vel_x: float = 0.0,
        own_vel_y: float = 0.0,
        opponents: list[tuple[float, float, float]],
        projectiles: list[tuple[float, float, float, float]],
        tick: int,
        phase: RoundPhase,
    ) -> np.ndarray:
        """Construct the observation vector.

        opponents: list of (x, y, gun_angle).
        projectiles: list of (x, y, vx, vy). Will be sorted by distance to
        the agent (nearest first) and truncated/padded to max_projectiles.
        """
        obs = np.zeros(self._obs_dim, dtype=np.float32)

        obs[0] = own_x / self._arena_w
        obs[1] = own_y / self._arena_h
        obs[2] = (own_gun_angle % math.tau) / math.tau
        obs[3] = _clamp_unit(own_vel_x / self._max_player_speed)
        obs[4] = _clamp_unit(own_vel_y / self._max_player_speed)

        offset = OWN_FEATURES
        for opp_x, opp_y, opp_angle in opponents[: self._max_opponents]:
            dx = opp_x - own_x
            dy = opp_y - own_y
            distance = math.hypot(dx, dy)
            angle_to_target = math.atan2(dy, dx) if distance > 0 else 0.0
            obs[offset + 0] = dx / self._diag
            obs[offset + 1] = dy / self._diag
            obs[offset + 2] = distance / self._diag
            obs[offset + 3] = (angle_to_target % math.tau) / math.tau
            obs[offset + 4] = (opp_angle % math.tau) / math.tau
            offset += PER_OPPONENT_FEATURES
        # Skip unused opponent slots (already zero from np.zeros)
        offset = OWN_FEATURES + self._max_opponents * PER_OPPONENT_FEATURES

        sorted_projectiles = sorted(
            projectiles,
            key=lambda p: math.hypot(p[0] - own_x, p[1] - own_y),
        )
        for proj_x, proj_y, proj_vx, proj_vy in sorted_projectiles[
            : self._max_projectiles
        ]:
            obs[offset + 0] = (proj_x - own_x) / self._diag
            obs[offset + 1] = (proj_y - own_y) / self._diag
            obs[offset + 2] = proj_vx / self._max_v
            obs[offset + 3] = proj_vy / self._max_v
            obs[offset + 4] = 1.0
            offset += PER_PROJECTILE_FEATURES
        offset = (
            OWN_FEATURES
            + self._max_opponents * PER_OPPONENT_FEATURES
            + self._max_projectiles * PER_PROJECTILE_FEATURES
        )

        obs[offset] = min(1.0, max(0.0, float(tick) / float(self._max_ticks)))
        offset += 1
        obs[offset + _PHASE_INDEX[phase]] = 1.0

        return obs


def _clamp_unit(value: float) -> float:
    return max(-1.0, min(1.0, value))

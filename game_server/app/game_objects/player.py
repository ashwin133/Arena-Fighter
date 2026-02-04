from __future__ import annotations

import math
from typing import TYPE_CHECKING

from app.protocol import PlayerSnapshot

if TYPE_CHECKING:
    from app.room.arena import Arena


class Player:
    """Authoritative representation of a player in the game room."""

    def __init__(self, player_id: str, x: float, y: float) -> None:
        self.player_id = player_id
        self.x = x
        self.y = y
        self.gun_angle = 0.0
        self.score = 0
        self.last_fire_time = 0.0
        self.accel_x = 0.0
        self.accel_y = 0.0
        self.vel_x = 0.0
        self.vel_y = 0.0
        self.last_seq = 0

    def apply_input(self, move_x: float, move_y: float, seq: int) -> None:
        """Update the player's intended acceleration from the latest input."""
        if seq < self.last_seq:
            return
        self.last_seq = seq
        self.accel_x, self.accel_y = self._normalize_move(move_x, move_y)

    def step(
        self,
        dt: float,
        accel_scale: float,
        arena: "Arena",
        air_resistance: float,
    ) -> None:
        """Advance the player's velocity and position for the timestep."""
        # for testing
        # self.accel_x = random() * 2 - 1
        # self.accel_y = random() * 2 - 1
        self.vel_x += self.accel_x * accel_scale * dt
        self.vel_y += self.accel_y * accel_scale * dt

        drag = max(0.0, 1.0 - air_resistance * dt)
        self.vel_x *= drag
        self.vel_y *= drag

        next_x = self.x + self.vel_x * dt
        next_y = self.y + self.vel_y * dt

        clamped_x, clamped_y = arena.clamp_position(next_x, next_y)
        if clamped_x != next_x:
            self.vel_x = 0.0
        if clamped_y != next_y:
            self.vel_y = 0.0

        self.x = clamped_x
        self.y = clamped_y

    def snapshot(self, is_you: bool) -> PlayerSnapshot:
        """Create a snapshot payload for this player."""
        return PlayerSnapshot(
            id=self.player_id,
            x=self.x,
            y=self.y,
            is_you=is_you,
            gun_angle=self.gun_angle,
            score=self.score,
        )

    @staticmethod
    def _clamp(value: float, min_value: float, max_value: float) -> float:
        return max(min_value, min(value, max_value))

    @classmethod
    def _normalize_move(cls, x: float, y: float) -> tuple[float, float]:
        x = cls._clamp(x, -1.0, 1.0)
        y = cls._clamp(y, -1.0, 1.0)
        length = math.hypot(x, y)
        if length > 1.0:
            x /= length
            y /= length
        return x, y

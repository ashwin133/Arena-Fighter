from __future__ import annotations

import math
from typing import TYPE_CHECKING

from app.protocol import InputMessage, PlayerSnapshot
from app.room.arena import Arena

if TYPE_CHECKING:
    from app.room.bot_models import BotControlStrategy


class Player:
    """Authoritative representation of a player in the game room."""

    def __init__(
        self,
        player_id: str,
        x: float,
        y: float,
    ) -> None:
        self.player_id = player_id
        self.x = x
        self.y = y
        self.gun_angle = 0.0
        self.score = 0
        self.last_fire_time = 0.0
        self.fire_pressed = False
        self.accel_x = 0.0
        self.accel_y = 0.0
        self.vel_x = 0.0
        self.vel_y = 0.0
        self.last_seq = 0
        self.reset_hits()

    def reset_hits(self) -> None:
        self.hit_count = 0
        self.scoring_hits = 0
        self.freeze_duration = 0.0
        self.freeze_remaining = 0.0
        self.hit_cooldown = 0.0

    @property
    def frozen(self) -> bool:
        return self.freeze_remaining > 1e-9

    def take_hit(self, duration: float, cooldown: float) -> bool:
        """Record the impact and report whether it started a new cooldown."""
        self.hit_count += 1
        if self.hit_cooldown > 1e-9 or self.frozen:
            return False
        self.freeze_duration = duration
        self.freeze_remaining = duration
        self.hit_cooldown = cooldown
        if self.frozen:
            self.vel_x = self.vel_y = 0.0
        return True

    @property
    def is_bot(self) -> bool:
        """Return whether this player is a bot (i.e. a Bot subclass instance)."""
        return isinstance(self, Bot)

    def apply_input(self, message: InputMessage) -> None:
        """Update the player's intended acceleration from the latest input."""
        if message.seq < self.last_seq:
            return
        self.last_seq = message.seq
        self.accel_x, self.accel_y = self._normalize_move(
            message.move.x, message.move.y
        )
        self.fire_pressed = message.fire

    def step(
        self,
        dt: float,
        accel_scale: float,
        arena: Arena,
        air_resistance: float,
    ) -> None:
        """Advance the player's velocity and position for the timestep."""
        self.hit_cooldown = max(0.0, self.hit_cooldown - dt)
        if self.frozen:
            self.freeze_remaining = max(0.0, self.freeze_remaining - dt)
            return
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
            hit_count=self.hit_count,
            scoring_hits=self.scoring_hits,
            cooldown_seconds=round(max(self.hit_cooldown, self.freeze_remaining), 9),
            frozen=self.frozen,
            freeze_fraction=(
                self.freeze_remaining / self.freeze_duration if self.frozen else 0.0
            ),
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


class Bot(Player):
    """A bot player that carries its own decision strategy."""

    def __init__(
        self,
        player_id: str,
        x: float,
        y: float,
        strategy: BotControlStrategy,
    ) -> None:
        super().__init__(player_id, x, y)
        self.strategy = strategy

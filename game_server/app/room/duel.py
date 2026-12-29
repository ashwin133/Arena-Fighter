"""Frozen 65k policy from self-play experiment 001."""

import math
from pathlib import Path

import numpy as np
from numpy.typing import NDArray

from app.room.action_mapping import action_to_control
from app.room.actions import PlayerAction
from app.room.bot_models import BotControlStrategy, BotWorldView
from app.room.round_phase import RoundPhase

# These scales and slot counts are part of the checkpoint's input format.
BOARD = 2000.0
DIAGONAL = math.hypot(BOARD, BOARD)
BULLET_SPEED = 800.0
TRAINING_TICKS = 1800
ACTION_TICKS = 6


def observation(view: BotWorldView, tick: int) -> NDArray[np.float32]:
    """Encode an active round in the exact order used by the duel trainer."""
    me = view.me
    x, y = me.x / BOARD, me.y / BOARD
    obs = np.zeros(114, dtype=np.float32)
    obs[:5] = (
        x,
        y,
        (me.gun_angle % math.tau) / math.tau,
        math.tanh(me.vel_x / 1000),
        math.tanh(me.vel_y / 1000),
    )

    # The second opponent slot stays empty in a duel.
    for i, other in enumerate(view.others[:2]):
        dx, dy = other.x - me.x, other.y - me.y
        start = 5 + 5 * i
        obs[start : start + 5] = (
            dx / DIAGONAL,
            dy / DIAGONAL,
            math.hypot(dx, dy) / DIAGONAL,
            (math.atan2(dy, dx) % math.tau) / math.tau,
            (other.gun_angle % math.tau) / math.tau,
        )

    nearest = sorted(view.projectiles, key=lambda p: math.hypot(p.x - me.x, p.y - me.y))
    for i, shot in enumerate(nearest[:10]):
        dx, dy = shot.x - me.x, shot.y - me.y
        vx, vy = shot.vx - me.vel_x, shot.vy - me.vel_y
        speed_squared = vx * vx + vy * vy
        seconds = (
            max(0.0, -(dx * vx + dy * vy) / speed_squared) if speed_squared else 0.0
        )
        miss = math.hypot(dx + seconds * vx, dy + seconds * vy)
        start = 15 + 9 * i
        obs[start : start + 9] = (
            dx / DIAGONAL,
            dy / DIAGONAL,
            shot.vx / BULLET_SPEED,
            shot.vy / BULLET_SPEED,
            1.0,
            math.tanh(vx / BULLET_SPEED),
            math.tanh(vy / BULLET_SPEED),
            seconds / (1 + seconds),
            miss / (100 + miss),
        )

    obs[105:109] = (x, (BOARD - me.x) / BOARD, y, (BOARD - me.y) / BOARD)
    obs[109] = min(1.0, tick / TRAINING_TICKS)
    obs[111] = 1.0  # ACTIVE in the four phase indicators
    return obs


class DuelStrategy(BotControlStrategy):
    """One instance per room. Hold each greedy decision for six active ticks."""

    def __init__(self) -> None:
        with np.load(
            Path(__file__).with_name("duel_65k.npz"), allow_pickle=False
        ) as data:
            self.weights = dict(data)
        self._start: int | None = None
        self._action = PlayerAction()

    def action_id(self, obs: NDArray[np.float32]) -> int:
        # Linear, ReLU, linear, ReLU, linear. Softmax preserves the argmax.
        w = self.weights
        hidden = np.maximum(w["network.0.weight"] @ obs + w["network.0.bias"], 0)
        hidden = np.maximum(w["network.2.weight"] @ hidden + w["network.2.bias"], 0)
        logits = w["network.4.weight"] @ hidden + w["network.4.bias"]
        return int(logits.argmax())

    def decide(self, view: BotWorldView) -> PlayerAction:
        if view.phase != RoundPhase.ACTIVE or not view.others:
            self._start = None
            return PlayerAction()
        if self._start is None or view.tick == 0:
            self._start = view.tick
        tick = view.tick - self._start
        if tick % ACTION_TICKS == 0:
            self._action = action_to_control(self.action_id(observation(view, tick)))
        return self._action

"""Bot strategy that runs a trained REINFORCE policy."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import numpy as np
from gymnasium import spaces

from app.room.bot_models import BotControlOutput, BotControlStrategy, BotWorldView
from training.action_mapping import N_ACTIONS, action_to_control
from training.observation import ObservationBuilder


def _load_policy(model_path: Path, env_id: str) -> Any:
    from rl_sandbox.policy.reinforce import ReinforcePolicy

    return ReinforcePolicy.load(model_path, expected_env_id=env_id)


class RLBotStrategy(BotControlStrategy):
    """BotControlStrategy that loads a REINFORCE checkpoint and runs inference."""

    def __init__(
        self,
        model_path: Path,
        env_id: str,
        obs_builder: ObservationBuilder,
    ) -> None:
        self._policy = _load_policy(model_path, env_id)
        self._obs_builder = obs_builder
        self._action_space = spaces.Discrete(N_ACTIONS)

    def decide(self, view: BotWorldView) -> BotControlOutput:
        opponents = [(other.x, other.y, other.gun_angle) for other in view.others]
        projectiles = [
            (projectile.x, projectile.y, projectile.vx, projectile.vy)
            for projectile in view.projectiles
        ]
        obs: np.ndarray = self._obs_builder.build(
            own_x=view.me.x,
            own_y=view.me.y,
            own_gun_angle=view.me.gun_angle,
            own_vel_x=view.me.vel_x,
            own_vel_y=view.me.vel_y,
            opponents=opponents,
            projectiles=projectiles,
            tick=view.tick,
            phase=view.phase,
        )
        action_id = self._policy.choose_action(self._action_space, obs)
        return action_to_control(action_id)

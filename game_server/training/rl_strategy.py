"""Bot strategy that runs a trained REINFORCE policy.

Used to deploy a trained agent as an in-server bot. Note: BotWorldView
does not expose projectile state, so this strategy zero-pads the
projectile features when building observations — the deployed agent
sees a strict subset of what it trained on. For full-fidelity
deployment, use the WebSocket visualizer (training/visualize.py)
which receives complete snapshots.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
from gymnasium import spaces
from rl_sandbox.policy.reinforce import ReinforcePolicy

from app.room.bot_models import BotControlOutput, BotControlStrategy, BotWorldView
from training.action_mapping import N_ACTIONS, action_to_control
from training.observation import ObservationBuilder


class RLBotStrategy(BotControlStrategy):
    """BotControlStrategy that loads a REINFORCE checkpoint and runs inference."""

    def __init__(
        self,
        model_path: Path,
        env_id: str,
        obs_builder: ObservationBuilder,
    ) -> None:
        self._policy = ReinforcePolicy.load(model_path, expected_env_id=env_id)
        self._obs_builder = obs_builder
        self._action_space = spaces.Discrete(N_ACTIONS)

    def decide(self, view: BotWorldView) -> BotControlOutput:
        opponents = [(other.x, other.y, other.gun_angle) for other in view.others]
        obs: np.ndarray = self._obs_builder.build(
            own_x=view.me.x,
            own_y=view.me.y,
            own_gun_angle=view.me.gun_angle,
            opponents=opponents,
            projectiles=[],  # BotWorldView does not expose projectiles
            tick=view.tick,
            phase=view.phase,
        )
        action_id = self._policy.choose_action(self._action_space, obs)
        return action_to_control(action_id)

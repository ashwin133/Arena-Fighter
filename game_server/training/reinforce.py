"""Arena movement exploration for the RL Sandbox v0.5.0 trainer."""

import math
from collections.abc import Mapping
from typing import Any

import gymnasium as gym
import numpy as np
import torch
from rl_sandbox.envs.registry import EnvSpec
from rl_sandbox.models.training import (
    DecisionCallback,
    EpisodeContext,
    EpisodeMetrics,
    TrainingConfig,
)
from rl_sandbox.policy.reinforce import ReinforcePolicy
from rl_sandbox.training.reinforce import ReinforceTrainer
from rl_sandbox.training.trajectory import ReinforceTrajectory, TrainingDecision
from torch.distributions import Categorical

from training.action_mapping import N_ACTIONS, N_FIRE_STATES, N_MOVEMENT_DIRECTIONS


class ArenaPolicy(ReinforcePolicy):
    """Sample joint actions while rewarding exploration across movement choices."""

    @staticmethod
    def movement_entropy(probs: torch.Tensor) -> torch.Tensor:
        """Merge fire and hold-fire probabilities for each direction, including idle."""
        by_fire = probs.unflatten(-1, (N_FIRE_STATES, N_MOVEMENT_DIRECTIONS))
        movement = by_fire.sum(dim=-2)
        return -(movement * movement.clamp_min(1e-12).log()).sum(dim=-1)

    def sample_with_entropy(
        self, observation: np.ndarray, *, on_decision: DecisionCallback | None = None
    ) -> tuple[TrainingDecision, torch.Tensor]:
        """Use one forward pass for the sampled action, bonus and optional recording."""
        probs = self._probabilities(observation)
        dist = Categorical(probs)
        action = dist.sample()
        decision = TrainingDecision(
            action=int(action.item()),
            log_prob=dist.log_prob(action),
            entropy=dist.entropy().item(),
        )
        if on_decision is not None:
            on_decision(self._snapshot(observation, probs, decision.action))
        return decision, self.movement_entropy(probs[0])


class ArenaReinforceTrainer(ReinforceTrainer):
    """Keep scheduling, evaluation, return calculations and checkpoints in RL Sandbox."""

    def __init__(
        self,
        env: gym.Env,
        config: TrainingConfig,
        spec: EnvSpec,
        *,
        movement_entropy_weight: float = 0.0,
    ) -> None:
        if not math.isfinite(movement_entropy_weight) or movement_entropy_weight < 0:
            raise ValueError("movement_entropy_weight must be finite and non-negative")
        super().__init__(env, config, spec)
        if self._action_size != N_ACTIONS:
            raise ValueError(f"Arena Fighter requires {N_ACTIONS} joint actions")
        self._policy = ArenaPolicy(self._network)
        self.movement_entropy_weight = movement_entropy_weight

    def _run_episode(
        self,
        episode_idx: int,
        *,
        reset_options: Mapping[str, Any] | None = None,
        on_decision: DecisionCallback | None = None,
    ) -> EpisodeMetrics:
        if self.movement_entropy_weight == 0:
            return super()._run_episode(
                episode_idx, reset_options=reset_options, on_decision=on_decision
            )

        assert isinstance(self._policy, ArenaPolicy)
        trajectory = ReinforceTrajectory()
        movement_entropies: list[torch.Tensor] = []
        options = dict(reset_options or {})
        options["episode_context"] = EpisodeContext(
            mode="training", episode_idx=episode_idx
        )
        obs, _ = self._env.reset(options=options)
        while True:
            decision, entropy = self._policy.sample_with_entropy(
                obs, on_decision=on_decision
            )
            obs, reward, terminated, truncated, _ = self._env.step(decision.action)
            trajectory.append(decision, float(reward))
            movement_entropies.append(entropy)
            if terminated or truncated:
                break

        returns = self.compute_returns(trajectory.rewards, self._config.gamma)
        weights = self._normalise_returns(returns)
        policy_loss = self._compute_loss(trajectory.log_probs, weights)
        # Both terms sum over the same decisions, independent of the game tick rate.
        loss = (
            policy_loss
            - self.movement_entropy_weight * torch.stack(movement_entropies).sum()
        )

        self._optimizer.zero_grad()
        loss.backward()
        self._optimizer.step()
        return EpisodeMetrics(
            episode=episode_idx,
            total_reward=trajectory.total_reward,
            steps=len(trajectory.steps),
            loss=loss.item(),
            entropy=trajectory.mean_entropy,
        )

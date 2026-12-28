"""Arena REINFORCE with batched returns and optional movement exploration."""

import logging
import math
from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any

import gymnasium as gym
import numpy as np
import torch
from rl_sandbox.envs.registry import EnvSpec
from rl_sandbox.models.training import (
    DecisionCallback,
    EpisodeContext,
    EpisodeMetrics,
    EvalResult,
    TrainingConfig,
    TrainingResult,
)
from rl_sandbox.policy.reinforce import ReinforcePolicy
from rl_sandbox.training.reinforce import (
    EVAL_EPISODE_COUNT,
    EVAL_INTERVAL_EPISODES,
    LOG_INTERVAL_EPISODES,
    ReinforceTrainer,
)
from rl_sandbox.training.trajectory import ReinforceTrajectory, TrainingDecision
from torch.distributions import Categorical

from training.action_mapping import N_ACTIONS, N_FIRE_STATES, N_MOVEMENT_DIRECTIONS

logger = logging.getLogger(__name__)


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


@dataclass
class _Episode:
    index: int
    trajectory: ReinforceTrajectory = field(default_factory=ReinforceTrajectory)
    movement_entropies: list[torch.Tensor] = field(default_factory=list)


class ArenaReinforceTrainer(ReinforceTrainer):
    """Collect complete games under one policy before each Adam update."""

    def __init__(
        self,
        env: gym.Env,
        config: TrainingConfig,
        spec: EnvSpec,
        *,
        movement_entropy_weight: float = 0.0,
        episodes_per_batch: int = 1,
    ) -> None:
        if not math.isfinite(movement_entropy_weight) or movement_entropy_weight < 0:
            raise ValueError("movement_entropy_weight must be finite and non-negative")
        if type(episodes_per_batch) is not int or episodes_per_batch < 1:
            raise ValueError("episodes_per_batch must be a positive integer")
        self.episodes_per_batch = episodes_per_batch
        super().__init__(env, config, spec)
        if self._action_size != N_ACTIONS:
            raise ValueError(f"Arena Fighter requires {N_ACTIONS} joint actions")
        self._policy = ArenaPolicy(self._network)
        self.movement_entropy_weight = movement_entropy_weight

    def train(
        self,
        *,
        eval_interval: int | None = EVAL_INTERVAL_EPISODES,
        eval_episodes: int = EVAL_EPISODE_COUNT,
        final_eval: bool = True,
        reset_options: Mapping[str, Any] | None = None,
        on_decision: DecisionCallback | None = None,
    ) -> TrainingResult:
        """Evaluate on schedule, including when a batch is still being collected."""
        count = self._config.num_episodes
        if count < 1:
            raise ValueError("num_episodes must be positive")
        if eval_interval is not None and (
            type(eval_interval) is not int or eval_interval < 1
        ):
            raise ValueError("eval_interval must be a positive integer or None")
        if type(eval_episodes) is not int or eval_episodes < 1:
            raise ValueError("eval_episodes must be a positive integer")

        batch: list[_Episode] = []
        metrics: list[EpisodeMetrics] = []
        evaluations: list[EvalResult] = []

        def evaluate(index: int, *, final: bool = False) -> None:
            result = self._evaluate(
                index,
                eval_episodes=eval_episodes,
                is_final=final,
                reset_options=reset_options,
                on_decision=on_decision,
            )
            evaluations.append(result)
            logger.info(
                "%s evaluation after %d episodes, mean reward %.3f",
                "Final" if final else "Periodic",
                index + 1,
                result.mean_reward,
            )

        for index in range(count):
            batch.append(self._collect_episode(index, reset_options, on_decision))
            completed = index + 1
            if len(batch) == self.episodes_per_batch or completed == count:
                metrics.extend(self._update_batch(batch))
                batch.clear()
            if eval_interval is not None and completed % eval_interval == 0:
                evaluate(index)

        if final_eval:
            evaluate(count - 1, final=True)
        recent = metrics[-self._spec.rolling_window :]
        average = float(np.mean([episode.total_reward for episode in recent]))
        return TrainingResult(
            episodes=metrics,
            config=self._config,
            env_spec=self._spec,
            final_avg_reward=average,
            solved=average >= self._spec.solved_reward_threshold,
            evaluations=evaluations,
        )

    def _collect_episode(
        self,
        index: int,
        reset_options: Mapping[str, Any] | None,
        on_decision: DecisionCallback | None,
    ) -> _Episode:
        assert isinstance(self._policy, ArenaPolicy)
        episode = _Episode(index)
        options = dict(reset_options or {})
        options["episode_context"] = EpisodeContext(mode="training", episode_idx=index)
        obs, _ = self._env.reset(options=options)
        while True:
            if self.movement_entropy_weight:
                decision, entropy = self._policy.sample_with_entropy(
                    obs, on_decision=on_decision
                )
                episode.movement_entropies.append(entropy)
            else:
                decision = self._policy.sample_for_training(
                    obs, on_decision=on_decision
                )
            obs, reward, terminated, truncated, _ = self._env.step(decision.action)
            episode.trajectory.append(decision, float(reward))
            if terminated or truncated:
                return episode

    def _update_batch(self, batch: list[_Episode]) -> list[EpisodeMetrics]:
        """Discount separately, normalize jointly, then average the episode losses."""
        returns: list[float] = []
        for episode in batch:
            returns.extend(
                self.compute_returns(episode.trajectory.rewards, self._config.gamma)
            )
        lengths = [len(episode.trajectory.steps) for episode in batch]
        weights = self._normalise_returns(returns).split(lengths)

        losses = []
        metrics = []
        for episode, episode_weights in zip(batch, weights, strict=True):
            trajectory = episode.trajectory
            loss = self._compute_loss(trajectory.log_probs, episode_weights)
            if episode.movement_entropies:
                bonus = torch.stack(episode.movement_entropies).sum()
                loss = loss - self.movement_entropy_weight * bonus
            losses.append(loss)
            metrics.append(
                EpisodeMetrics(
                    episode=episode.index,
                    total_reward=trajectory.total_reward,
                    steps=len(trajectory.steps),
                    loss=loss.item(),
                    entropy=trajectory.mean_entropy,
                )
            )
            if episode.index == 0 or (episode.index + 1) % LOG_INTERVAL_EPISODES == 0:
                logger.info(
                    "Episode %d reward %.3f, loss %.4f, entropy %.3f",
                    episode.index + 1,
                    trajectory.total_reward,
                    loss.item(),
                    trajectory.mean_entropy,
                )

        self._optimizer.zero_grad()
        batch_loss = torch.stack(losses).mean()
        batch_loss.backward()
        self._optimizer.step()
        return metrics

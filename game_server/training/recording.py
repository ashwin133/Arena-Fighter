"""Optional recording of selected Arena Fighter episodes."""

from collections.abc import Callable
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any, SupportsFloat

import gymnasium as gym
import numpy as np
from rl_sandbox.models.training import EpisodeContext, PolicyDecision

from training.arena_env import ArenaSnapshot
from training.diagnostics import Decision, DecisionBuffer
from training.dodge import DodgeEnv

if TYPE_CHECKING:
    from training.live import LivePublisher


@dataclass(frozen=True, slots=True)
class RecordedStep:
    action: int
    reward: float
    decision: Decision | None = None


@dataclass(slots=True)
class RecordedEpisode:
    """Step i takes the agent from frames[i] to frames[i + 1]."""

    context: EpisodeContext
    frames: list[ArenaSnapshot]
    steps: list[RecordedStep] = field(default_factory=list)
    terminated: bool = False
    truncated: bool = False


class EpisodeRecorder:
    """Select games, build each recording and deliver completed episodes."""

    def __init__(
        self,
        *,
        record_every: int | None = None,
        record_evaluations: bool = False,
        on_episode: Callable[[RecordedEpisode], None] | None = None,
    ) -> None:
        if record_every is not None and (
            type(record_every) is not int or record_every < 1
        ):
            raise ValueError("record_every must be a positive integer or None")
        self.record_every = record_every
        self.record_evaluations = record_evaluations
        self.episodes: list[RecordedEpisode] = []
        self._on_episode = (
            on_episode if on_episode is not None else self.episodes.append
        )
        self._current: RecordedEpisode | None = None

    @property
    def is_recording(self) -> bool:
        return self._current is not None

    def should_record(self, context: EpisodeContext) -> bool:
        """Count training episodes from one and select evaluation games separately."""
        if context.mode == "evaluation":
            return self.record_evaluations
        if self.record_every is None:
            return False
        episode_number = context.episode_idx + 1
        return episode_number % self.record_every == 0

    def start_episode(
        self, context: EpisodeContext, initial_frame: ArenaSnapshot
    ) -> None:
        """Begin a selected episode with the state before the first action."""
        if self.is_recording:
            raise RuntimeError("Cannot replace an unfinished recording")
        self._current = RecordedEpisode(context=context, frames=[initial_frame])

    def record_step(
        self,
        action: int,
        reward: float,
        frame: ArenaSnapshot,
        decision: Decision | None = None,
    ) -> None:
        """Pair the action and reward with the resulting state."""
        if self._current is None:
            raise RuntimeError("No active recording")
        self._current.steps.append(
            RecordedStep(action=action, reward=reward, decision=decision)
        )
        self._current.frames.append(frame)

    def finish_episode(self, *, terminated: bool, truncated: bool) -> None:
        """Store the completed game and release the active recording."""
        if self._current is None:
            raise RuntimeError("No active recording")
        if not (terminated or truncated):
            raise ValueError("An episode must terminate or truncate before completion")
        self._current.terminated = terminated
        self._current.truncated = truncated
        self._on_episode(self._current)
        self._current = None

    def discard_episode(self) -> None:
        """Drop only the unfinished game when the environment closes."""
        self._current = None


class RecordingWrapper(gym.Wrapper):
    """Capture a selected game from its initial state through its terminal tick."""

    def __init__(
        self,
        env: gym.Env,
        recorder: EpisodeRecorder,
        *,
        live: "LivePublisher | None" = None,
        decisions: DecisionBuffer | None = None,
    ) -> None:
        super().__init__(env)
        self.recorder = recorder
        self.live = live
        self.decisions = decisions
        self.context: EpisodeContext | None = None
        self.total_reward = 0.0
        self._snapshot = env.get_wrapper_attr("snapshot")
        self._policy_decision: PolicyDecision | None = None
        self._dodge = env.unwrapped if isinstance(env.unwrapped, DodgeEnv) else None
        if self._dodge is not None:
            self._dodge.on_tick = self._record_tick

    def reset(
        self, *, seed: int | None = None, options: dict[str, Any] | None = None
    ) -> tuple[np.ndarray, dict[str, Any]]:
        if self.recorder.is_recording:
            raise RuntimeError("Cannot reset with an unfinished recording")
        context = options.get("episode_context") if options else None
        if not isinstance(context, EpisodeContext):
            raise ValueError(
                "Recording requires an EpisodeContext in options['episode_context']"
            )

        result = self.env.reset(seed=seed, options=options)
        self.context = context
        self.total_reward = 0.0
        if self.recorder.should_record(context):
            self.recorder.start_episode(context, initial_frame=self._snapshot())
        return result

    def step(
        self, action: int
    ) -> tuple[np.ndarray, SupportsFloat, bool, bool, dict[str, Any]]:
        # Consume once per policy decision, even when this game is skipped.
        self._policy_decision = (
            self.decisions.take(action) if self.decisions is not None else None
        )
        result = self.env.step(action)
        if self._dodge is None:
            _, reward, terminated, truncated, _ = result
            self._record_tick(action, float(reward), terminated, truncated)
        return result

    def _record_tick(
        self, action: int, reward: float, terminated: bool, truncated: bool
    ) -> None:
        self.total_reward += float(reward)
        publish = self.live is not None and self.live.due()
        if not self.recorder.is_recording and not publish:
            return

        policy_decision = self._policy_decision
        decision = (
            Decision.from_policy(policy_decision)
            if policy_decision is not None
            else None
        )
        frame = self._snapshot()
        if self.recorder.is_recording:
            self.recorder.record_step(
                action=int(action), reward=float(reward), frame=frame, decision=decision
            )
            if terminated or truncated:
                self.recorder.finish_episode(terminated=terminated, truncated=truncated)

        if publish and self.live is not None and self.context is not None:
            self.live.publish(
                self.context,
                frame,
                RecordedStep(int(action), float(reward), decision),
                self.total_reward,
            )

    def close(self) -> None:
        if self._dodge is not None:
            self._dodge.on_tick = None
        self.recorder.discard_episode()
        super().close()

"""Optional, in-memory recording of selected Arena Fighter episodes."""

from dataclasses import dataclass, field
from typing import Any, SupportsFloat

import gymnasium as gym
import numpy as np
from rl_sandbox.models.training import EpisodeContext

from training.arena_env import ArenaSnapshot


@dataclass(frozen=True, slots=True)
class RecordedStep:
    action: int
    reward: float


@dataclass(slots=True)
class RecordedEpisode:
    """Step i takes the agent from frames[i] to frames[i + 1]."""

    context: EpisodeContext
    frames: list[ArenaSnapshot]
    steps: list[RecordedStep] = field(default_factory=list)
    terminated: bool = False
    truncated: bool = False


class EpisodeRecorder:
    """Keep completed games in memory, selecting independently of evaluation cadence."""

    def __init__(
        self, *, record_every: int | None = None, record_evaluations: bool = False
    ) -> None:
        if record_every is not None and (
            type(record_every) is not int or record_every < 1
        ):
            raise ValueError("record_every must be a positive integer or None")
        self.record_every = record_every
        self.record_evaluations = record_evaluations
        self.episodes: list[RecordedEpisode] = []

    def should_record(self, context: EpisodeContext) -> bool:
        """Count training episodes from one and select evaluation games separately."""
        if context.mode == "evaluation":
            return self.record_evaluations
        if self.record_every is None:
            return False
        episode_number = context.episode_idx + 1
        return episode_number % self.record_every == 0


class RecordingWrapper(gym.Wrapper):
    """Capture a selected game from its initial state through its terminal tick."""

    def __init__(self, env: gym.Env, recorder: EpisodeRecorder) -> None:
        super().__init__(env)
        self.recorder = recorder
        self._snapshot = env.get_wrapper_attr("snapshot")
        self._current: RecordedEpisode | None = None

    def reset(
        self, *, seed: int | None = None, options: dict[str, Any] | None = None
    ) -> tuple[np.ndarray, dict[str, Any]]:
        if self._current is not None:
            raise RuntimeError("Cannot reset with an unfinished recording")
        context = options.get("episode_context") if options else None
        if not isinstance(context, EpisodeContext):
            raise ValueError(
                "Recording requires an EpisodeContext in options['episode_context']"
            )

        result = self.env.reset(seed=seed, options=options)
        if self.recorder.should_record(context):
            self._current = RecordedEpisode(context=context, frames=[self._snapshot()])
        return result

    def step(
        self, action: int
    ) -> tuple[np.ndarray, SupportsFloat, bool, bool, dict[str, Any]]:
        result = self.env.step(action)
        episode = self._current
        if episode is None:
            return result

        _, reward, terminated, truncated, _ = result
        episode.steps.append(RecordedStep(action=int(action), reward=float(reward)))
        episode.frames.append(self._snapshot())
        if terminated or truncated:
            episode.terminated = terminated
            episode.truncated = truncated
            self.recorder.episodes.append(episode)
            self._current = None
        return result

    def close(self) -> None:
        self._current = None
        super().close()

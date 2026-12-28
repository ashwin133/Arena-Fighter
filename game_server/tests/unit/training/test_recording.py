"""Exercise recording against the real Gymnasium step and reset contracts."""

from unittest.mock import patch

import numpy as np
import pytest

from training.arena_env import ArenaEnv
from training.config import TrainingConfig

pytest.importorskip("rl_sandbox")

from rl_sandbox.models.training import EpisodeContext

from training.recording import EpisodeRecorder, RecordingWrapper


@pytest.mark.parametrize("interval", [0, -1, False, 1.5])
def test_invalid_recording_interval(interval: int) -> None:
    with pytest.raises(ValueError, match="record_every"):
        EpisodeRecorder(record_every=interval)


def test_missing_context_is_never_treated_as_training() -> None:
    arena = ArenaEnv()
    recorder = EpisodeRecorder(record_every=1)
    env = RecordingWrapper(arena, recorder)
    with pytest.raises(ValueError, match="episode_context"):
        env.reset()
    with pytest.raises(ValueError, match="episode_context"):
        env.reset(options={"episode_context": "training"})
    assert not recorder.episodes


@pytest.mark.parametrize(
    "round_seconds, max_ticks, terminated, truncated",
    [(0.05, 10, True, False), (1.0, 3, False, True), (0.05, 3, True, True)],
    ids=["round-end", "tick-limit", "both"],
)
def test_capture_keeps_the_initial_state_and_every_transition(
    round_seconds: float, max_ticks: int, terminated: bool, truncated: bool
) -> None:
    config = TrainingConfig(
        max_opponents=0,
        opponent_difficulties=(),
        round_length_seconds=round_seconds,
        max_ticks_per_episode=max_ticks,
        boundary_zone_fraction=0.5,
    )
    recorder = EpisodeRecorder(record_every=1)
    arena = ArenaEnv(config=config)
    env = RecordingWrapper(arena, recorder)
    reference = ArenaEnv(config=config)
    context = EpisodeContext("training", 0)
    options = {"episode_context": context, "other": 42}

    with patch.object(arena, "reset", wraps=arena.reset) as reset:
        observation, info = env.reset(seed=42, options=options)
        reset.assert_called_once_with(seed=42, options=options)
    expected_obs, expected_info = reference.reset(seed=42, options=options)
    np.testing.assert_array_equal(observation, expected_obs)
    assert info == expected_info

    actions = [3, 5, 7]
    expected_rewards = []
    expected_frames = [reference.snapshot()]
    for action in actions:
        assert not recorder.episodes
        result = env.step(action)
        expected = reference.step(action)
        np.testing.assert_array_equal(result[0], expected[0])
        assert result[1:] == expected[1:]
        expected_rewards.append(float(expected[1]))
        expected_frames.append(reference.snapshot())

    (episode,) = recorder.episodes
    assert episode.context == context
    assert episode.frames == expected_frames
    assert [frame.tick for frame in episode.frames] == [0, 1, 2, 3]
    assert [step.action for step in episode.steps] == actions
    assert [step.reward for step in episode.steps] == expected_rewards
    assert episode.terminated is terminated
    assert episode.truncated is truncated


def test_unselected_games_make_no_snapshot_calls() -> None:
    arena = ArenaEnv(config=TrainingConfig(max_ticks_per_episode=2))
    recorder = EpisodeRecorder(record_every=2)
    with patch.object(arena, "snapshot", wraps=arena.snapshot) as snapshot:
        env = RecordingWrapper(arena, recorder)
        for context in [
            EpisodeContext("training", 0),
            EpisodeContext("evaluation", 0, 0),
            EpisodeContext("evaluation", 0, 0, is_final=True),
        ]:
            env.reset(options={"episode_context": context})
            env.step(0)
            env.step(0)
        snapshot.assert_not_called()
        assert not recorder.episodes

        env.reset(options={"episode_context": EpisodeContext("training", 1)})
        env.step(0)
        env.step(0)
        assert snapshot.call_count == 3


def test_early_reset_cannot_silently_drop_a_selected_episode() -> None:
    recorder = EpisodeRecorder(record_every=1)
    env = RecordingWrapper(ArenaEnv(), recorder)
    env.reset(options={"episode_context": EpisodeContext("training", 0)})
    with pytest.raises(RuntimeError, match="unfinished"):
        env.reset(options={"episode_context": EpisodeContext("training", 1)})
    env.close()
    assert not recorder.episodes


def test_selection_happens_once_per_reset_and_stops_at_episode_end() -> None:
    arena = ArenaEnv(config=TrainingConfig(max_ticks_per_episode=2))
    recorder = EpisodeRecorder(record_every=2)
    selected = EpisodeContext("training", 1)
    skipped = EpisodeContext("training", 2)

    with (
        patch.object(recorder, "should_record", wraps=recorder.should_record) as select,
        patch.object(arena, "snapshot", wraps=arena.snapshot) as snapshot,
    ):
        env = RecordingWrapper(arena, recorder)
        env.reset(options={"episode_context": selected})
        env.step(3)
        env.step(0)
        env.reset(options={"episode_context": skipped})
        env.step(5)
        env.step(0)

    assert select.call_count == 2
    assert snapshot.call_count == 3
    assert len(recorder.episodes) == 1
    episode = recorder.episodes[0]
    assert episode.context == selected
    assert [step.action for step in episode.steps] == [3, 0]

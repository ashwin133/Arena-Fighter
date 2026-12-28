"""Exercise recording against the real Gymnasium step and reset contracts."""

from pathlib import Path
from unittest.mock import patch

import numpy as np
import pytest

from app.room.round_phase import RoundPhase
from training.arena_env import ArenaEnv, ArenaSnapshot
from training.config import TrainingConfig

pytest.importorskip("rl_sandbox")

from rl_sandbox.models.training import EpisodeContext

from training.recording import EpisodeRecorder, RecordedStep, RecordingWrapper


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
    assert recorder.is_recording
    env.close()
    assert not recorder.is_recording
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


def _frame(tick: int) -> ArenaSnapshot:
    return ArenaSnapshot(
        tick=tick,
        elapsed_seconds=tick / 60,
        phase=RoundPhase.ACTIVE,
        players=(),
        projectiles=(),
    )


def test_recorder_builds_a_complete_episode_without_a_wrapper() -> None:
    recorder = EpisodeRecorder(record_every=1)
    context = EpisodeContext("training", 0)
    recorder.start_episode(context, _frame(0))
    recorder.record_step(action=3, reward=1.0, frame=_frame(1))
    recorder.record_step(action=7, reward=-2.0, frame=_frame(2))
    assert recorder.is_recording
    assert not recorder.episodes

    recorder.finish_episode(terminated=False, truncated=True)

    assert not recorder.is_recording
    (episode,) = recorder.episodes
    assert episode.context == context
    assert episode.frames == [_frame(0), _frame(1), _frame(2)]
    assert episode.steps == [RecordedStep(3, 1.0), RecordedStep(7, -2.0)]
    assert not episode.terminated
    assert episode.truncated


def test_recorder_rejects_steps_and_completion_outside_an_episode() -> None:
    recorder = EpisodeRecorder(record_every=1)
    with pytest.raises(RuntimeError, match="No active"):
        recorder.record_step(0, 1.0, _frame(1))
    with pytest.raises(RuntimeError, match="No active"):
        recorder.finish_episode(terminated=True, truncated=False)
    assert not recorder.episodes


def test_discard_only_removes_the_unfinished_episode() -> None:
    recorder = EpisodeRecorder(record_every=1)
    first = EpisodeContext("training", 0)
    recorder.start_episode(first, _frame(0))
    recorder.record_step(3, 1.0, _frame(1))
    recorder.finish_episode(terminated=True, truncated=False)

    recorder.start_episode(EpisodeContext("training", 1), _frame(0))
    with pytest.raises(RuntimeError, match="unfinished"):
        recorder.start_episode(EpisodeContext("training", 2), _frame(0))
    recorder.discard_episode()

    assert not recorder.is_recording
    assert [episode.context for episode in recorder.episodes] == [first]


def test_recorder_keeps_recording_without_an_end_flag() -> None:
    recorder = EpisodeRecorder(record_every=1)
    recorder.start_episode(EpisodeContext("training", 0), _frame(0))
    recorder.record_step(0, 0.0, _frame(1))
    with pytest.raises(ValueError, match="terminate or truncate"):
        recorder.finish_episode(terminated=False, truncated=False)
    assert recorder.is_recording
    assert not recorder.episodes


def test_archive_preserves_entities_and_transitions(tmp_path: Path) -> None:
    from dataclasses import replace

    from app.protocol import PlayerSnapshot, ProjectileSnapshot
    from training.episode_file import read_archive, write_archive
    from training.recording import RecordedEpisode

    player = PlayerSnapshot(
        id="agent", x=2.5, y=4, score=3, frozen=True, freeze_fraction=0.8
    )
    bullet = ProjectileSnapshot(id="shot", owner_id="agent", x=1, y=2, vx=-1, vy=0)
    start = ArenaSnapshot(0, 0, RoundPhase.ACTIVE, (player,), ())
    middle = replace(start, tick=1, elapsed_seconds=1 / 60, projectiles=(bullet,))
    end = replace(start, tick=2, elapsed_seconds=2 / 60)
    context = EpisodeContext("training", 2)
    episode = RecordedEpisode(
        context,
        [start, middle, end],
        [RecordedStep(2, -0.25), RecordedStep(1, 1)],
        truncated=True,
    )
    path = tmp_path / "episode.npz"
    write_archive(path, "run", episode)
    assert read_archive(path, "run", context) == episode
    with pytest.raises(ValueError, match="identity"):
        read_archive(path, "another", context)
    with pytest.raises(ValueError, match="identity"):
        read_archive(path, "run", EpisodeContext("training", 1))
    episode.frames.pop()
    with pytest.raises(ValueError, match="frame"):
        write_archive(path, "run", episode)


def test_completed_games_are_released_when_delivered_to_a_sink() -> None:
    delivered: list[EpisodeContext] = []
    recorder = EpisodeRecorder(
        record_every=1, on_episode=lambda game: delivered.append(game.context)
    )
    env = RecordingWrapper(
        ArenaEnv(config=TrainingConfig(max_ticks_per_episode=1)), recorder
    )
    for index in range(2):
        context = EpisodeContext("training", index)
        env.reset(options={"episode_context": context})
        env.step(0)
        assert delivered[-1] == context
        assert not recorder.is_recording
        assert not recorder.episodes
    env.close()


def test_live_capture_is_capped_before_snapshot_and_never_drops_saved_ticks(
    tmp_path: Path,
) -> None:
    from training.live import LiveFrame, LivePublisher

    arena = ArenaEnv(config=TrainingConfig(max_ticks_per_episode=6))
    recorder = EpisodeRecorder(record_every=2)
    live = LivePublisher(tmp_path, fps=10)
    with (
        patch("training.live.monotonic", return_value=1) as now,
        patch.object(arena, "snapshot", wraps=arena.snapshot) as capture,
    ):
        env = RecordingWrapper(arena, recorder, live=live)
        env.reset(options={"episode_context": EpisodeContext("training", 0)})
        env.step(0)
        capture.assert_not_called()
        (tmp_path / "watch").touch()
        now.return_value = 1.2
        env.step(1)
        env.step(2)
        assert capture.call_count == 1
        now.return_value = 1.4
        env.step(3)
        assert capture.call_count == 2
        packet = LiveFrame.model_validate_json((tmp_path / "live.json").read_bytes())
        assert packet.frame.tick == 4
        assert packet.step.action == 3
        (tmp_path / "watch").unlink()
        now.return_value = 2
        env.step(4)
        env.step(5)
        assert capture.call_count == 2
        env.reset(options={"episode_context": EpisodeContext("training", 1)})
        for _ in range(6):
            env.step(0)
        assert len(recorder.episodes[0].frames) == 7
        assert capture.call_count == 9
    env.close()


def test_decision_buffer_rejects_missing_duplicate_and_mismatched_actions() -> None:
    from rl_sandbox.models.training import PolicyDecision

    from training.diagnostics import DecisionBuffer

    buffer = DecisionBuffer()
    decision = PolicyDecision(
        observation=np.array([1.0]), probs=np.array([0.3, 0.7]), action=1
    )
    with pytest.raises(RuntimeError, match="Missing"):
        buffer.take(1)
    buffer.capture(decision)
    with pytest.raises(RuntimeError, match="pending"):
        buffer.capture(decision)
    assert buffer.take(1) is decision
    buffer.capture(decision)
    with pytest.raises(RuntimeError, match="action"):
        buffer.take(0)

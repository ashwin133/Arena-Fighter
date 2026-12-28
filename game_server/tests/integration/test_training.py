"""Exercise the installed RL Sandbox wheel against the real arena simulation."""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING
from unittest.mock import patch

import gymnasium as gym
import numpy as np
import pytest

from training import ARENA_ENV_ID
from training.arena_env import ArenaEnv
from training.config import TrainingConfig

if TYPE_CHECKING:
    from rl_sandbox.models.training import EpisodeContext

# Docker integration tests collect this module without the optional training group.
# Import the training dependencies inside the tests so missing wheels fail in training CI.


def test_trainer_runs_bounded_episodes_and_evaluates() -> None:
    from rl_sandbox.envs.registry import EnvSpec
    from rl_sandbox.models.training import TrainingConfig as AlgorithmConfig
    from rl_sandbox.training.reinforce import ReinforceTrainer

    from training.train import SOLVED_REWARD_THRESHOLD

    arena = TrainingConfig(max_opponents=1, max_ticks_per_episode=3)
    spec = EnvSpec(
        env_id=ARENA_ENV_ID,
        physics_tick_s=arena.dt,
        solved_reward_threshold=SOLVED_REWARD_THRESHOLD,
        default_max_steps=arena.max_ticks_per_episode,
    )
    algorithm = AlgorithmConfig(num_episodes=2, hidden_size=8)

    with gym.make(ARENA_ENV_ID, config=arena) as env:
        trainer = ReinforceTrainer(env=env, config=algorithm, spec=spec)
        result = trainer.train()

    assert len(result.episodes) == 2
    for episode in result.episodes:
        assert episode.steps == arena.max_ticks_per_episode
        assert episode.loss is not None
        assert np.isfinite(episode.loss)
        assert np.isfinite(episode.total_reward)
    final_evaluation = result.evaluations[-1]
    assert final_evaluation.episode == 1
    assert final_evaluation.n_episodes > 0
    assert np.isfinite(final_evaluation.mean_reward)


@pytest.fixture
def checkpoint(tmp_path: Path) -> Path:
    from training.train import main

    main(
        [
            "--episodes",
            "1",
            "--round-length-seconds",
            "0.2",
            "--output-dir",
            str(tmp_path),
        ]
    )
    model = tmp_path / "arenafighter-v0_best.pt"
    assert model.is_file()
    return model


def test_saved_policy_can_play_in_the_arena(checkpoint: Path) -> None:
    from rl_sandbox.policy.reinforce import ReinforcePolicy

    policy = ReinforcePolicy.load(checkpoint, expected_env_id=ARENA_ENV_ID)
    arena = TrainingConfig(max_opponents=1)
    with gym.make(ARENA_ENV_ID, config=arena) as env:
        observation, _ = env.reset(seed=42)
        action = policy.choose_greedy_action(observation)
        assert env.action_space.contains(action)
        next_observation, _, _, _, info = env.step(action)
        assert env.observation_space.contains(next_observation)
        assert info["step_count"] == 1


def test_warm_start_against_frozen_opponent(checkpoint: Path, tmp_path: Path) -> None:
    from rl_sandbox.policy.reinforce import ReinforcePolicy

    from training.train import main

    original_weights = checkpoint.read_bytes()
    output = tmp_path / "resumed"
    main(
        [
            "--episodes",
            "1",
            "--round-length-seconds",
            "0.2",
            "--init-model",
            str(checkpoint),
            "--opponent-model",
            str(checkpoint),
            "--output-dir",
            str(output),
        ]
    )

    assert checkpoint.read_bytes() == original_weights
    ReinforcePolicy.load(output / checkpoint.name, expected_env_id=ARENA_ENV_ID)


@pytest.mark.parametrize("model_option", ["--init-model", "--opponent-model"])
def test_rejects_checkpoint_from_another_environment(
    checkpoint: Path, model_option: str, tmp_path: Path
) -> None:
    from rl_sandbox.training.checkpoint import (
        ALGORITHM_REINFORCE,
        load_checkpoint,
        save_checkpoint,
    )

    from training.train import main

    model = load_checkpoint(checkpoint, ALGORITHM_REINFORCE, ARENA_ENV_ID)
    incompatible = tmp_path / "another-env.pt"
    save_checkpoint(model.model_copy(update={"env_id": "OtherArena-v0"}), incompatible)

    with pytest.raises(ValueError, match="OtherArena-v0"):
        main(
            [
                "--episodes",
                "1",
                "--round-length-seconds",
                "0.2",
                model_option,
                str(incompatible),
                "--output-dir",
                str(tmp_path),
            ]
        )


def _run_training(tmp_path: Path, episodes: int, *flags: str) -> list[EpisodeContext]:
    """Observe real ArenaEnv resets without replacing the simulation or trainer."""
    from training.train import main

    args = [
        "--episodes",
        str(episodes),
        "--round-length-seconds",
        "0.05",
        "--hidden-size",
        "8",
        "--output-dir",
        str(tmp_path),
        *flags,
    ]
    with patch.object(
        ArenaEnv, "reset", autospec=True, side_effect=ArenaEnv.reset
    ) as reset:
        main(args)

    assert (tmp_path / "arenafighter-v0_best.pt").is_file()
    return [call.kwargs["options"]["episode_context"] for call in reset.call_args_list]


def test_default_schedule_at_first_evaluation_boundary(tmp_path: Path) -> None:
    from rl_sandbox.models.training import EpisodeContext

    contexts = _run_training(tmp_path, 50)
    training = [EpisodeContext("training", i) for i in range(50)]
    periodic = [EpisodeContext("evaluation", 49, i) for i in range(5)]
    final = [EpisodeContext("evaluation", 49, i, is_final=True) for i in range(5)]
    assert contexts == training + periodic + final


def test_custom_schedule_identifies_each_game_at_reset(tmp_path: Path) -> None:
    from rl_sandbox.models.training import EpisodeContext

    contexts = _run_training(
        tmp_path, 4, "--eval-interval", "2", "--eval-episodes", "2"
    )
    assert contexts == [
        EpisodeContext("training", 0),
        EpisodeContext("training", 1),
        EpisodeContext("evaluation", 1, 0),
        EpisodeContext("evaluation", 1, 1),
        EpisodeContext("training", 2),
        EpisodeContext("training", 3),
        EpisodeContext("evaluation", 3, 0),
        EpisodeContext("evaluation", 3, 1),
        EpisodeContext("evaluation", 3, 0, is_final=True),
        EpisodeContext("evaluation", 3, 1, is_final=True),
    ]


@pytest.mark.parametrize(
    "flags, periodic, final",
    [
        (["--eval-interval", "none", "--final-eval"], False, True),
        (["--no-final-eval"], True, False),
        (["--eval-interval", "none", "--no-final-eval"], False, False),
    ],
    ids=["final-only", "periodic-only", "no-evaluation"],
)
def test_independent_evaluation_controls(
    tmp_path: Path, flags: list[str], periodic: bool, final: bool
) -> None:
    from rl_sandbox.models.training import EpisodeContext

    # Run to the default boundary so ignoring "none" would produce an extra game.
    contexts = _run_training(tmp_path, 50, "--eval-episodes", "1", *flags)
    expected = [EpisodeContext("training", i) for i in range(50)]
    if periodic:
        expected.append(EpisodeContext("evaluation", 49, 0))
    if final:
        expected.append(EpisodeContext("evaluation", 49, 0, is_final=True))
    assert contexts == expected


@pytest.mark.parametrize("option", ["--eval-interval", "--eval-episodes"])
@pytest.mark.parametrize("value", ["0", "-1", "1.5"])
def test_cli_rejects_invalid_evaluation_counts(
    option: str, value: str, capsys: pytest.CaptureFixture[str]
) -> None:
    from training.train import main

    with pytest.raises(SystemExit) as error:
        main([option, value])
    assert error.value.code == 2
    assert "positive integer" in capsys.readouterr().err


@pytest.mark.parametrize(
    "record_every, record_evaluations",
    [(2, True), (None, True), (2, False), (None, False)],
)
def test_recording_is_independent_of_evaluation_schedule(
    tmp_path: Path, record_every: int | None, record_evaluations: bool
) -> None:
    from rl_sandbox.models.training import EpisodeContext

    from training.recording import EpisodeRecorder
    from training.train import main

    recorder = EpisodeRecorder(
        record_every=record_every, record_evaluations=record_evaluations
    )
    main(
        [
            "--episodes",
            "4",
            "--eval-interval",
            "2",
            "--eval-episodes",
            "1",
            "--round-length-seconds",
            "0.05",
            "--output-dir",
            str(tmp_path),
        ],
        recorder=recorder,
    )
    expected: list[EpisodeContext] = []
    for index in (1, 3):
        if record_every is not None:
            expected.append(EpisodeContext("training", index))
        if record_evaluations:
            expected.append(EpisodeContext("evaluation", index, 0))
    if record_evaluations:
        expected.append(EpisodeContext("evaluation", 3, 0, is_final=True))

    assert [episode.context for episode in recorder.episodes] == expected
    for episode in recorder.episodes:
        assert [frame.tick for frame in episode.frames] == [0, 1, 2, 3]
    assert (tmp_path / "arenafighter-v0_best.pt").is_file()


def test_default_training_never_requests_a_snapshot(tmp_path: Path) -> None:
    with patch.object(ArenaEnv, "snapshot") as snapshot:
        _run_training(tmp_path, 1)
    snapshot.assert_not_called()
    assert not (tmp_path / "runs").exists()


def test_reopen_selected_games_after_training(tmp_path: Path) -> None:
    from rl_sandbox.models.training import EpisodeContext, EpisodeMetrics, EvalResult

    from training.persistence import RecordingReader
    from training.train import main

    main(
        [
            "--episodes",
            "2",
            "--eval-interval",
            "2",
            "--eval-episodes",
            "2",
            "--round-length-seconds",
            "0.05",
            "--gamma",
            "0.9",
            "--record-every",
            "2",
            "--record-evaluations",
            "--output-dir",
            str(tmp_path),
        ]
    )
    (run,) = (tmp_path / "runs").iterdir()
    reader = RecordingReader(run)
    manifest = reader.manifest
    assert manifest.run_id == run.name
    assert manifest.algorithm.gamma == 0.9
    assert manifest.arena.simulation.tick_hz == 60
    assert manifest.arena.simulation.round.round_length_seconds == 0.05
    assert manifest.rl_sandbox_version == "0.5.0"
    assert manifest.record_every == 2
    metrics = reader.read_metrics()
    assert [m.episode for m in metrics if isinstance(m, EpisodeMetrics)] == [0, 1]
    assert [m.is_final for m in metrics if isinstance(m, EvalResult)] == [False, True]

    training = EpisodeContext("training", 1)
    final = EpisodeContext("evaluation", 1, 1, is_final=True)
    assert reader.list_episodes() == [
        training,
        EpisodeContext("evaluation", 1, 0),
        EpisodeContext("evaluation", 1, 1),
        EpisodeContext("evaluation", 1, 0, is_final=True),
        final,
    ]
    assert len(list((run / "episodes").glob("*.npz"))) == 5
    (run / "episodes" / "000001-training.npz").write_bytes(b"broken")
    episode = reader.read_episode(final)
    assert episode.context == final
    assert [frame.tick for frame in episode.frames] == [0, 1, 2, 3]
    assert len(episode.steps) == 3
    assert episode.terminated
    assert all(step.decision is None for step in episode.steps)
    assert (tmp_path / "arenafighter-v0_best.pt").is_file()


def test_viewer_reads_one_archive_without_a_trainer(tmp_path: Path) -> None:
    from fastapi.testclient import TestClient

    from training.train import main
    from training.viewer_api import create_app

    root = tmp_path / "runs"
    client = TestClient(create_app(root))
    assert client.get("/viewer/runs").json() == []
    main(
        [
            "--episodes",
            "2",
            "--round-length-seconds",
            "0.05",
            "--record-every",
            "1",
            "--eval-episodes",
            "1",
            "--record-evaluations",
            "--output-dir",
            str(tmp_path),
        ]
    )
    (run,) = client.get("/viewer/runs").json()
    url = "/viewer/runs/" + run["run_id"]
    index = client.get(url).json()
    assert len(index["episodes"]) == 3
    assert index["manifest"]["arena"]["simulation"]["tick_hz"] == 60
    assert len(client.get(url + "/metrics").json()) == 3
    first, _, final = index["episodes"]
    (root / run["run_id"] / "episodes" / (first["key"] + ".npz")).write_bytes(b"bad")
    assert client.get(url + "/episodes/" + first["key"]).status_code == 422
    with patch(
        "training.persistence.RecordingReader.list_episodes",
        side_effect=AssertionError("Directory scan"),
    ):
        episode = client.get(url + "/episodes/" + final["key"]).json()
    assert episode["context"]["is_final"]
    assert len(episode["frames"]) == len(episode["steps"]) + 1 == 4
    assert client.get(url + "/episodes/manifest").status_code == 404
    assert client.get("/viewer/runs/secrets").status_code == 404


def test_live_api_replaces_frames_and_keeps_all_recorded_ticks(tmp_path: Path) -> None:
    from fastapi.testclient import TestClient

    from training.arena_env import ArenaSnapshot
    from training.live import LivePublisher
    from training.recording import RecordedStep
    from training.train import main
    from training.viewer_api import create_app

    client = TestClient(create_app(tmp_path / "runs"))
    ticks = []
    live_steps = []
    publish = LivePublisher.publish

    def observe(
        publisher: LivePublisher,
        context: EpisodeContext,
        frame: ArenaSnapshot,
        step: RecordedStep,
        total_reward: float,
    ) -> None:
        url = f"/viewer/runs/{publisher.directory.name}/live"
        publish(publisher, context, frame, step, total_reward)
        packet = client.get(url).json()
        ticks.append(packet["frame"]["tick"])
        live_steps.append(packet["step"])

    def connect(publisher: LivePublisher) -> bool:
        client.get(f"/viewer/runs/{publisher.directory.name}/live")
        return (publisher.directory / "watch").exists()

    with (
        patch.object(LivePublisher, "due", connect),
        patch.object(LivePublisher, "publish", observe),
    ):
        main(
            [
                "--episodes",
                "1",
                "--no-final-eval",
                "--round-length-seconds",
                "0.05",
                "--record-every",
                "1",
                "--live",
                "--diagnostics",
                "--output-dir",
                str(tmp_path),
            ]
        )
    assert ticks == [1, 2, 3]
    (run,) = client.get("/viewer/runs").json()
    url = "/viewer/runs/" + run["run_id"]
    assert client.get(url + "/live").json() is None
    recorded = client.get(url + "/episodes/000000-training").json()
    assert len(recorded["frames"]) == 4
    assert live_steps == recorded["steps"]
    assert all(len(step["decision"]["probs"]) == 18 for step in live_steps)


def test_diagnostics_match_original_forward_passes(tmp_path: Path) -> None:
    from rl_sandbox.training.networks import PolicyNetwork
    from torch import Tensor

    from training.persistence import RecordingReader
    from training.train import main

    original = PolicyNetwork.forward
    inputs = []
    outputs = []

    def observe(model: PolicyNetwork, x: Tensor) -> Tensor:
        result = original(model, x)
        inputs.append(x[0].tolist())
        outputs.append(result[0].detach().tolist())
        return result

    with patch.object(PolicyNetwork, "forward", observe):
        main(
            [
                "--episodes",
                "2",
                "--round-length-seconds",
                "0.05",
                "--record-every",
                "2",
                "--eval-interval",
                "2",
                "--eval-episodes",
                "1",
                "--record-evaluations",
                "--diagnostics",
                "--output-dir",
                str(tmp_path),
            ]
        )
    (run,) = (tmp_path / "runs").iterdir()
    reader = RecordingReader(run)
    assert reader.manifest.diagnostics
    training, periodic, final = [reader.read_episode(c) for c in reader.list_episodes()]
    # Four three-step games. The first training game was intentionally skipped.
    assert len(outputs) == 12
    recorded = training.steps + periodic.steps + final.steps
    assert len(recorded) == 9
    for i, step in enumerate(recorded, start=3):
        assert step.decision is not None
        assert list(step.decision.observation) == inputs[i]
        assert list(step.decision.probs) == outputs[i]
        assert len(step.decision.probs) == 18
    for step in periodic.steps + final.steps:
        assert step.decision is not None
        assert step.action == np.argmax(step.decision.probs)


def test_diagnostics_leave_seeded_training_unchanged(tmp_path: Path) -> None:
    import random

    import torch

    from training.train import main

    args = [
        "--episodes",
        "2",
        "--round-length-seconds",
        "0.1",
        "--no-final-eval",
        "--max-opponents",
        "0",
    ]
    checkpoints = []
    for mode in ("baseline", "observed"):
        random.seed(101)
        np.random.seed(101)
        torch.manual_seed(101)
        output = tmp_path / mode
        options = ["--record-every", "1", "--diagnostics"] if mode == "observed" else []
        main([*args, "--output-dir", str(output), *options])
        checkpoints.append(
            torch.load(output / "arenafighter-v0_best.pt", weights_only=True)[
                "state_dict"
            ]
        )
    baseline, observed = checkpoints
    for key in baseline:
        assert torch.equal(baseline[key], observed[key])


def test_live_only_diagnostics_follow_the_sampled_tick(tmp_path: Path) -> None:
    from training.live import LiveFrame, LivePublisher
    from training.train import main

    with patch.object(LivePublisher, "due", side_effect=[False, True, False]):
        main(
            [
                "--episodes",
                "1",
                "--no-final-eval",
                "--round-length-seconds",
                "0.05",
                "--diagnostics",
                "--live",
                "--output-dir",
                str(tmp_path),
            ]
        )

    (run,) = (tmp_path / "runs").iterdir()
    frame = LiveFrame.model_validate_json((run / "live.json").read_bytes())
    assert frame.frame.tick == 2
    assert frame.step.decision is not None
    assert len(frame.step.decision.probs) == 18
    assert not list((run / "episodes").glob("*.npz"))


def test_scenario_training_and_evaluation_replay(tmp_path: Path) -> None:
    from training.persistence import RecordingReader
    from training.scenario import corner_spawn
    from training.tasks import EscapeCorner
    from training.train import main

    layout = tmp_path / "layout.json"
    layout.write_text(corner_spawn().model_dump_json())
    main(
        [
            "--scenario",
            str(layout),
            "--task",
            "escape-corner",
            "--episodes",
            "1",
            "--eval-episodes",
            "1",
            "--round-length-seconds",
            "0.1",
            "--record-every",
            "1",
            "--record-evaluations",
            "--output-dir",
            str(tmp_path),
        ]
    )
    (run,) = (tmp_path / "runs").iterdir()
    reader = RecordingReader(run)
    assert reader.manifest.arena.scenario == corner_spawn()
    assert reader.manifest.arena.task == EscapeCorner()
    training, final = reader.list_episodes()
    assert final.is_final
    for context in (training, final):
        episode = reader.read_episode(context)
        assert [(p.x, p.y) for p in episode.frames[0].players] == [
            (50, 50),
            (300, 50),
            (50, 300),
        ]
        assert episode.terminated
        assert abs(episode.steps[0].reward) < 0.001


def test_corner_drill_can_reuse_larger_match_checkpoint(tmp_path: Path) -> None:
    from training.train import main

    common = [
        "--episodes",
        "1",
        "--eval-episodes",
        "1",
        "--round-length-seconds",
        "0.1",
        "--max-opponents",
        "3",
    ]
    main([*common, "--output-dir", str(tmp_path)])
    checkpoint_path = tmp_path / "arenafighter-v0_best.pt"
    main(
        [
            *common,
            "--init-model",
            str(checkpoint_path),
            "--scenario",
            "corner",
            "--task",
            "escape-corner",
            "--output-dir",
            str(tmp_path / "drill"),
        ]
    )
    assert (tmp_path / "drill" / checkpoint_path.name).is_file()


def test_dodge_replays_and_checkpoint_transfer_to_match(tmp_path: Path) -> None:
    from training.persistence import RecordingReader
    from training.train import main

    common = [
        "--episodes",
        "1",
        "--eval-episodes",
        "1",
        "--max-opponents",
        "2",
        "--round-length-seconds",
        "0.2",
    ]
    main(
        [
            *common,
            "--task",
            "dodge",
            "--aim-std-degrees",
            "7",
            "--spawn-distance",
            "400",
            "--projectile-speed",
            "500",
            "--spawn-interval",
            "0.1",
            "--diagnostics",
            "--record-every",
            "1",
            "--record-evaluations",
            "--output-dir",
            str(tmp_path),
        ]
    )
    (run,) = (tmp_path / "runs").iterdir()
    reader = RecordingReader(run)
    config = reader.manifest.arena
    assert config.opponent_difficulties == ()
    assert config.max_opponents == 2
    assert config.dodge is not None
    assert config.dodge.aim_std_degrees == 7
    assert config.simulation.combat.projectile_speed == 500
    training, final = reader.list_episodes()
    assert final.is_final
    for context in (training, final):
        game = reader.read_episode(context)
        assert len(game.frames[0].projectiles) == 1
        assert len(game.frames[6].projectiles) == 2
        assert game.steps[0].decision is not None
        assert game.steps[-1].reward == pytest.approx(1.01)
        assert game.terminated and not game.truncated
    checkpoint_path = tmp_path / "arenafighter-v0_best.pt"
    main(
        [
            *common,
            "--init-model",
            str(checkpoint_path),
            "--output-dir",
            str(tmp_path / "match"),
        ]
    )
    assert (tmp_path / "match" / checkpoint_path.name).is_file()


@pytest.mark.parametrize(
    "options",
    [
        ["--task", "dodge", "--scenario", "corner"],
        ["--task", "dodge", "--opponent-model", "opponent.pt"],
        ["--aim-std-degrees", "5"],
        ["--task", "pursuit", "--spawn-interval", "1"],
        ["--task", "dodge", "--max-turn-rate", "1"],
        ["--task", "homing-dodge", "--wall-penalty", "0.1"],
        ["--task", "homing-dodge", "--max-turn-rate", "0"],
    ],
)
def test_reject_incompatible_dodge_options(options: list[str]) -> None:
    from training.train import main

    with pytest.raises(SystemExit, match="2"):
        main(options)


@pytest.mark.parametrize("task", ["homing-dodge", "pursuit"])
def test_repeated_dodge_records_every_tick(task: str, tmp_path: Path) -> None:
    from training.persistence import RecordingReader
    from training.train import main

    main(
        [
            "--task",
            task,
            "--episodes",
            "1",
            "--eval-episodes",
            "1",
            "--round-length-seconds",
            "0.15",
            "--gamma",
            "0.9",
            "--record-every",
            "1",
            "--diagnostics",
            "--output-dir",
            str(tmp_path),
        ]
    )
    (run,) = (tmp_path / "runs").iterdir()
    reader = RecordingReader(run)
    manifest = reader.manifest
    assert manifest.algorithm.gamma == pytest.approx(0.9**6)
    assert manifest.arena.dodge is not None
    assert manifest.arena.dodge.gamma == 0.9
    game = reader.read_episode(reader.list_episodes()[0])
    assert len(game.steps) == 9
    assert game.terminated
    assert game.steps[0].decision is not None
    assert all(step.action == game.steps[0].action for step in game.steps[:6])

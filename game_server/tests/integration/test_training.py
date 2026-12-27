"""Exercise the installed RL Sandbox wheel against the real arena simulation."""

from pathlib import Path

import gymnasium as gym
import numpy as np
import pytest

from training import ARENA_ENV_ID
from training.config import TrainingConfig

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

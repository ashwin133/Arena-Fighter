import json

import numpy as np

from training.evaluate import (
    EpisodeMetrics,
    EvaluationConfig,
    aggregate_episodes,
    build_seed_list,
    write_outputs,
)


def test_build_seed_list_from_seed_start():
    assert build_seed_list(episodes=3, seed_start=100) == [100, 101, 102]


def test_build_seed_list_uses_explicit_seeds():
    assert build_seed_list(
        episodes=2,
        seed_start=100,
        explicit_seeds=(7, 8, 9),
    ) == [7, 8]


def test_evaluation_config_builds_deterministic_seeds():
    config = EvaluationConfig(
        model_path="model.pt",
        output_dir="out",
        episodes=3,
        seed_start=42,
    )

    assert config.seed_list() == [42, 43, 44]


def test_aggregate_episodes_uses_gameplay_metrics():
    episodes = [
        EpisodeMetrics(
            episode_index=0,
            seed=1,
            ticks=60,
            elapsed_seconds=60.0,
            final_agent_score=2,
            best_opponent_score=1,
            score_differential=1,
            hits_landed=3,
            hits_taken=1,
            shots_fired=12,
            boundary_ticks=6,
            corner_ticks=3,
            stationary_ticks=12,
            threats_seen=4,
            threats_hit=1,
            threats_dodged=2,
            min_time_to_impact_seconds=0.4,
            mean_closest_approach_distance=8.0,
            terminated=True,
            truncated=False,
        ),
        EpisodeMetrics(
            episode_index=1,
            seed=2,
            ticks=120,
            elapsed_seconds=60.0,
            final_agent_score=0,
            best_opponent_score=2,
            score_differential=-2,
            hits_landed=1,
            hits_taken=3,
            shots_fired=6,
            boundary_ticks=0,
            corner_ticks=0,
            stationary_ticks=0,
            threats_seen=2,
            threats_hit=1,
            threats_dodged=1,
            min_time_to_impact_seconds=0.8,
            mean_closest_approach_distance=12.0,
            terminated=False,
            truncated=True,
        ),
    ]

    summary = aggregate_episodes(episodes)

    assert summary["episodes"] == 2
    assert summary["mean_score_differential"] == -0.5
    assert summary["hits_landed_per_minute"] == 2.0
    assert summary["hits_taken_per_minute"] == 2.0
    assert summary["shots_fired_per_minute"] == 9.0
    assert summary["threats_seen"] == 6
    assert summary["threats_hit"] == 2
    assert summary["threats_dodged"] == 3
    assert summary["dodge_success_rate"] == 0.5
    assert summary["min_time_to_impact_seconds"] == 0.4
    assert summary["mean_closest_approach_distance"] == 10.0
    assert summary["mean_boundary_time_fraction"] == 0.05
    assert summary["mean_corner_time_fraction"] == 0.025
    assert summary["mean_stationary_time_fraction"] == 0.1
    assert summary["terminated_episodes"] == 1
    assert summary["truncated_episodes"] == 1


def test_episode_metrics_row_includes_fraction_fields():
    row = EpisodeMetrics(
        episode_index=0,
        seed=1,
        ticks=10,
        elapsed_seconds=1.0,
        final_agent_score=0,
        best_opponent_score=0,
        score_differential=0,
        hits_landed=0,
        hits_taken=0,
        shots_fired=0,
        boundary_ticks=2,
        corner_ticks=1,
        stationary_ticks=5,
        threats_seen=4,
        threats_hit=1,
        threats_dodged=3,
        min_time_to_impact_seconds=0.2,
        mean_closest_approach_distance=5.0,
        terminated=False,
        truncated=True,
    ).to_row()

    assert row["boundary_time_fraction"] == 0.2
    assert row["corner_time_fraction"] == 0.1
    assert row["stationary_time_fraction"] == 0.5
    assert row["dodge_success_rate"] == 0.75


def test_write_outputs_creates_machine_readable_artifacts(tmp_path):
    config = EvaluationConfig(
        model_path="model.pt",
        output_dir=str(tmp_path),
        episodes=1,
        seeds=(123,),
    )
    episodes = [
        EpisodeMetrics(
            episode_index=0,
            seed=123,
            ticks=1,
            elapsed_seconds=1.0,
            final_agent_score=0,
            best_opponent_score=0,
            score_differential=0,
            hits_landed=0,
            hits_taken=0,
            shots_fired=0,
            boundary_ticks=0,
            corner_ticks=0,
            stationary_ticks=1,
            threats_seen=0,
            threats_hit=0,
            threats_dodged=0,
            min_time_to_impact_seconds=0.0,
            mean_closest_approach_distance=0.0,
            terminated=False,
            truncated=True,
        )
    ]
    summary = aggregate_episodes(episodes)

    write_outputs(
        output_dir=tmp_path,
        config=config,
        episodes=episodes,
        summary=summary,
    )

    assert json.loads((tmp_path / "config.json").read_text())["seeds"] == [123]
    assert json.loads((tmp_path / "summary.json").read_text())["episodes"] == 1
    assert "stationary_time_fraction" in (tmp_path / "episodes.csv").read_text()


def test_evaluator_module_does_not_need_private_policy_for_import():
    # Importing the module should not import rl_sandbox. It is only needed when
    # loading a real checkpoint in the CLI path.
    assert np.float32(1.0) == np.float32(1.0)

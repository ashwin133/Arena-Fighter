from training.benchmark import (
    build_benchmark_variants,
    build_experiment_command,
    write_benchmark_report,
)


def test_build_benchmark_variants_includes_reward_and_curriculum_variants(tmp_path):
    variants = build_benchmark_variants(
        output_root=tmp_path,
        train_episodes=10,
        max_opponents=1,
        round_length_seconds=30.0,
    )

    assert [variant.name for variant in variants] == [
        "score_boundary",
        "score_boundary_threat",
        "score_boundary_potential",
        "score_boundary_threat_potential",
        "curriculum_potential",
    ]
    assert "--reward-policy score_boundary_threat" in variants[1].train_command
    assert "training.curriculum" in variants[-1].train_command


def test_build_experiment_command_uses_all_checkpoints(tmp_path):
    variants = build_benchmark_variants(
        output_root=tmp_path,
        train_episodes=10,
        max_opponents=1,
        round_length_seconds=30.0,
    )

    command = build_experiment_command(
        output_root=tmp_path,
        variants=variants,
        eval_episodes=5,
        seed_start=123,
        max_opponents=1,
        round_length_seconds=30.0,
    )

    assert "python -m training.experiment" in command
    assert "--checkpoint score_boundary=" in command
    assert "--checkpoint curriculum_potential=" in command
    assert "--episodes 5" in command
    assert "--seed-start 123" in command


def test_write_benchmark_report_contains_train_and_eval_commands(tmp_path):
    variants = build_benchmark_variants(
        output_root=tmp_path,
        train_episodes=10,
        max_opponents=1,
        round_length_seconds=30.0,
    )
    experiment_command = build_experiment_command(
        output_root=tmp_path,
        variants=variants,
        eval_episodes=5,
        seed_start=123,
        max_opponents=1,
        round_length_seconds=30.0,
    )

    report_path = tmp_path / "benchmark.md"
    write_benchmark_report(
        report_path=report_path,
        variants=variants,
        experiment_command=experiment_command,
    )

    report = report_path.read_text(encoding="utf-8")
    assert "# First Controlled RL Benchmark" in report
    assert "score_boundary_threat_potential" in report
    assert experiment_command in report

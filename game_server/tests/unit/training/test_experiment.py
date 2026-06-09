import pytest

from training.experiment import (
    CheckpointSpec,
    build_evaluation_jobs,
    parse_checkpoint_spec,
    write_markdown_report,
)


def test_parse_checkpoint_spec_requires_name_path_form():
    spec = parse_checkpoint_spec("baseline=models/baseline.pt")

    assert spec.name == "baseline"
    assert str(spec.model_path) == "models/baseline.pt"


def test_parse_checkpoint_spec_rejects_invalid_form():
    with pytest.raises(ValueError):
        parse_checkpoint_spec("models/baseline.pt")


def test_build_evaluation_jobs_uses_same_seed_pack(tmp_path):
    jobs = build_evaluation_jobs(
        checkpoints=[
            CheckpointSpec("baseline", tmp_path / "baseline.pt"),
            CheckpointSpec("threat", tmp_path / "threat.pt"),
        ],
        output_root=tmp_path / "runs",
        episodes=5,
        seed_start=123,
        max_opponents=1,
        max_projectiles=15,
        difficulty="easy",
        round_length_seconds=30.0,
    )

    assert [job.checkpoint.name for job in jobs] == ["baseline", "threat"]
    assert jobs[0].config.seed_list() == [123, 124, 125, 126, 127]
    assert jobs[1].config.seed_list() == [123, 124, 125, 126, 127]
    assert "--model" in jobs[0].command()


def test_write_markdown_report_contains_comparison_table(tmp_path):
    report_path = tmp_path / "report.md"

    write_markdown_report(
        report_path=report_path,
        rows=[
            {
                "name": "baseline",
                "mean_score_differential": 1.0,
                "hits_taken_per_minute": 2.0,
                "dodge_success_rate": 0.25,
                "mean_corner_time_fraction": 0.1,
            }
        ],
    )

    report = report_path.read_text(encoding="utf-8")
    assert "# RL Experiment Report" in report
    assert "| baseline | 1.000 | 2.000 | 0.250 | 0.100 |" in report

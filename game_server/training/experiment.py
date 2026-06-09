"""Experiment runner for comparing checkpoints with fixed eval settings."""

from __future__ import annotations

import argparse
import json
import logging
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from training.evaluate import (
    EvaluationConfig,
    evaluate_policy,
    load_policy,
    write_outputs,
)

logger = logging.getLogger(__name__)
DEFAULT_OUTPUT_ROOT = Path("models/experiments")


@dataclass(frozen=True)
class CheckpointSpec:
    """Named checkpoint supplied to an experiment run."""

    name: str
    model_path: Path


@dataclass(frozen=True)
class EvaluationJob:
    """One planned checkpoint evaluation."""

    checkpoint: CheckpointSpec
    output_dir: Path
    config: EvaluationConfig

    def command(self) -> str:
        args = [
            "python -m training.evaluate",
            "--model",
            str(self.checkpoint.model_path),
            "--output-dir",
            str(self.output_dir),
            "--episodes",
            str(self.config.episodes),
            "--seed-start",
            str(self.config.seed_start),
            "--max-opponents",
            str(self.config.max_opponents),
            "--max-projectiles",
            str(self.config.max_projectiles),
            "--difficulty",
            self.config.difficulty,
            "--round-length-seconds",
            str(self.config.round_length_seconds),
        ]
        if self.config.opponent_model_path is not None:
            args.extend(["--opponent-model", self.config.opponent_model_path])
        return " ".join(args)


def parse_checkpoint_spec(raw: str) -> CheckpointSpec:
    """Parse a checkpoint spec in `name=path` form."""
    if "=" not in raw:
        raise ValueError("checkpoint must use name=path form")
    name, path = raw.split("=", 1)
    name = name.strip()
    path = path.strip()
    if not name or not path:
        raise ValueError("checkpoint name and path must be non-empty")
    return CheckpointSpec(name=name, model_path=Path(path))


def build_evaluation_jobs(
    *,
    checkpoints: list[CheckpointSpec],
    output_root: Path,
    episodes: int,
    seed_start: int,
    max_opponents: int,
    max_projectiles: int,
    difficulty: str,
    round_length_seconds: float,
    opponent_model_path: str | None = None,
) -> list[EvaluationJob]:
    """Build comparable evaluation jobs for a checkpoint set."""
    if not checkpoints:
        raise ValueError("at least one checkpoint is required")
    jobs: list[EvaluationJob] = []
    for checkpoint in checkpoints:
        output_dir = output_root / checkpoint.name
        config = EvaluationConfig(
            model_path=str(checkpoint.model_path),
            output_dir=str(output_dir),
            episodes=episodes,
            seed_start=seed_start,
            max_opponents=max_opponents,
            max_projectiles=max_projectiles,
            difficulty=difficulty,
            round_length_seconds=round_length_seconds,
            opponent_model_path=opponent_model_path,
        )
        jobs.append(
            EvaluationJob(
                checkpoint=checkpoint,
                output_dir=output_dir,
                config=config,
            )
        )
    return jobs


def write_markdown_report(
    *,
    report_path: Path,
    rows: list[dict[str, Any]],
) -> None:
    """Write a compact comparison report from summary rows."""
    report_path.parent.mkdir(parents=True, exist_ok=True)
    lines = [
        "# RL Experiment Report",
        "",
        "| Model | Score Diff | Hits Taken/min | Dodge Success | Corner Time |",
        "|---|---:|---:|---:|---:|",
    ]
    for row in rows:
        lines.append(
            "| {name} | {score:.3f} | {hits_taken:.3f} | {dodge:.3f} | "
            "{corner:.3f} |".format(
                name=row["name"],
                score=float(row.get("mean_score_differential", 0.0)),
                hits_taken=float(row.get("hits_taken_per_minute", 0.0)),
                dodge=float(row.get("dodge_success_rate", 0.0)),
                corner=float(row.get("mean_corner_time_fraction", 0.0)),
            )
        )
    report_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def _build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="training.experiment")
    parser.add_argument(
        "--checkpoint",
        action="append",
        required=True,
        help="Checkpoint spec in name=path form. Repeat for each model.",
    )
    parser.add_argument("--output-root", default=None)
    parser.add_argument("--episodes", type=int, default=100)
    parser.add_argument("--seed-start", type=int, default=10_000)
    parser.add_argument("--max-opponents", type=int, default=1)
    parser.add_argument("--max-projectiles", type=int, default=15)
    parser.add_argument(
        "--difficulty", choices=["easy", "medium", "hard"], default="easy"
    )
    parser.add_argument("--round-length-seconds", type=float, default=30.0)
    parser.add_argument("--opponent-model", default=None)
    parser.add_argument("--dry-run", action="store_true")
    return parser


def main(argv: list[str] | None = None) -> None:
    logging.basicConfig(
        level=logging.INFO, format="%(levelname)s %(name)s: %(message)s"
    )
    args = _build_arg_parser().parse_args(argv)
    output_root = Path(args.output_root or _default_output_root())
    checkpoints = [parse_checkpoint_spec(raw) for raw in args.checkpoint]
    jobs = build_evaluation_jobs(
        checkpoints=checkpoints,
        output_root=output_root,
        episodes=args.episodes,
        seed_start=args.seed_start,
        max_opponents=args.max_opponents,
        max_projectiles=args.max_projectiles,
        difficulty=args.difficulty,
        round_length_seconds=args.round_length_seconds,
        opponent_model_path=args.opponent_model,
    )

    rows: list[dict[str, Any]] = []
    for job in jobs:
        if args.dry_run:
            logger.info(job.command())
            continue
        policy = load_policy(job.checkpoint.model_path)
        episodes, summary = evaluate_policy(policy=policy, config=job.config)
        write_outputs(
            output_dir=job.output_dir,
            config=job.config,
            episodes=episodes,
            summary=summary,
        )
        rows.append({"name": job.checkpoint.name, **summary})

    if not args.dry_run:
        write_markdown_report(report_path=output_root / "report.md", rows=rows)
        (output_root / "report.json").write_text(
            json.dumps(rows, indent=2, sort_keys=True),
            encoding="utf-8",
        )
        logger.info(f"Wrote experiment report to {output_root}")


def _default_output_root() -> str:
    timestamp = datetime.now(UTC).strftime("%Y%m%d-%H%M%S")
    return str(DEFAULT_OUTPUT_ROOT / timestamp)


if __name__ == "__main__":
    main()

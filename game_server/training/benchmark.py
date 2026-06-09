"""First controlled RL benchmark plan/report generator."""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

DEFAULT_OUTPUT_ROOT = Path("models/benchmarks")


@dataclass(frozen=True)
class BenchmarkVariant:
    """One trainable benchmark variant."""

    name: str
    train_command: str
    checkpoint_path: Path


def build_benchmark_variants(
    *,
    output_root: Path,
    train_episodes: int,
    max_opponents: int,
    round_length_seconds: float,
) -> list[BenchmarkVariant]:
    """Build the first reward-policy benchmark matrix."""
    reward_policies = [
        "score_boundary",
        "score_boundary_threat",
        "score_boundary_potential",
        "score_boundary_threat_potential",
    ]
    variants: list[BenchmarkVariant] = []
    for policy in reward_policies:
        output_dir = output_root / policy
        command = (
            "python -m training.train "
            f"--episodes {train_episodes} "
            f"--max-opponents {max_opponents} "
            "--scenario combat_easy "
            f"--reward-policy {policy} "
            f"--round-length-seconds {round_length_seconds} "
            f"--output-dir {output_dir}"
        )
        variants.append(
            BenchmarkVariant(
                name=policy,
                train_command=command,
                checkpoint_path=output_dir / "arenafighter-v0_best.pt",
            )
        )

    curriculum_output = output_root / "curriculum_potential"
    curriculum_command = (
        "python -m training.curriculum "
        f"--episodes-per-stage {train_episodes} "
        f"--max-opponents {max_opponents} "
        "--reward-policy score_boundary_potential "
        f"--round-length-seconds {round_length_seconds} "
        f"--output-root {curriculum_output}"
    )
    variants.append(
        BenchmarkVariant(
            name="curriculum_potential",
            train_command=curriculum_command,
            checkpoint_path=(
                curriculum_output
                / "04-self_play"
                / "arenafighter-v0_best.pt"
            ),
        )
    )
    return variants


def build_experiment_command(
    *,
    output_root: Path,
    variants: list[BenchmarkVariant],
    eval_episodes: int,
    seed_start: int,
    max_opponents: int,
    round_length_seconds: float,
) -> str:
    """Build the fixed-seed experiment command for trained variants."""
    checkpoint_args = " ".join(
        f"--checkpoint {variant.name}={variant.checkpoint_path}"
        for variant in variants
    )
    return (
        "python -m training.experiment "
        f"{checkpoint_args} "
        f"--output-root {output_root / 'evaluation'} "
        f"--episodes {eval_episodes} "
        f"--seed-start {seed_start} "
        f"--max-opponents {max_opponents} "
        "--max-projectiles 15 "
        f"--round-length-seconds {round_length_seconds}"
    )


def write_benchmark_report(
    *,
    report_path: Path,
    variants: list[BenchmarkVariant],
    experiment_command: str,
) -> None:
    """Write the first controlled benchmark command report."""
    report_path.parent.mkdir(parents=True, exist_ok=True)
    lines = [
        "# First Controlled RL Benchmark",
        "",
        "## Train Variants",
        "",
    ]
    for variant in variants:
        lines.extend(
            [
                f"### {variant.name}",
                "",
                "```bash",
                variant.train_command,
                "```",
                "",
                f"Checkpoint: `{variant.checkpoint_path}`",
                "",
            ]
        )
    lines.extend(
        [
            "## Evaluate All Variants",
            "",
            "```bash",
            experiment_command,
            "```",
            "",
            "## Result Fields",
            "",
            "- `mean_score_differential`",
            "- `hits_taken_per_minute`",
            "- `dodge_success_rate`",
            "- `mean_corner_time_fraction`",
            "- `hits_landed_per_minute`",
            "",
            "Results should be selected from evaluation metrics, not shaped training reward.",
        ]
    )
    report_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def _build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="training.benchmark")
    parser.add_argument("--output-root", default=None)
    parser.add_argument("--train-episodes", type=int, default=2000)
    parser.add_argument("--eval-episodes", type=int, default=100)
    parser.add_argument("--seed-start", type=int, default=10_000)
    parser.add_argument("--max-opponents", type=int, default=1)
    parser.add_argument("--round-length-seconds", type=float, default=30.0)
    return parser


def main(argv: list[str] | None = None) -> None:
    args = _build_arg_parser().parse_args(argv)
    output_root = Path(args.output_root or _default_output_root())
    variants = build_benchmark_variants(
        output_root=output_root,
        train_episodes=args.train_episodes,
        max_opponents=args.max_opponents,
        round_length_seconds=args.round_length_seconds,
    )
    experiment_command = build_experiment_command(
        output_root=output_root,
        variants=variants,
        eval_episodes=args.eval_episodes,
        seed_start=args.seed_start,
        max_opponents=args.max_opponents,
        round_length_seconds=args.round_length_seconds,
    )
    write_benchmark_report(
        report_path=output_root / "benchmark.md",
        variants=variants,
        experiment_command=experiment_command,
    )


def _default_output_root() -> str:
    timestamp = datetime.now(UTC).strftime("%Y%m%d-%H%M%S")
    return str(DEFAULT_OUTPUT_ROOT / timestamp)


if __name__ == "__main__":
    main()

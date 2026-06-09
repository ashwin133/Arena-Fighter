"""Staged curriculum training runner for ArenaFighter-v0."""

from __future__ import annotations

import argparse
import logging
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

from training.scenarios import (
    COMBAT_EASY_SCENARIO,
    DODGE_MOVING_SHOOTER_SCENARIO,
    DODGE_STATIC_SHOOTER_SCENARIO,
    SELF_PLAY_SCENARIO,
    ScenarioId,
)

logger = logging.getLogger(__name__)
DEFAULT_OUTPUT_ROOT = Path("models/curriculum")
DEFAULT_STAGES: tuple[ScenarioId, ...] = (
    DODGE_STATIC_SHOOTER_SCENARIO,
    DODGE_MOVING_SHOOTER_SCENARIO,
    COMBAT_EASY_SCENARIO,
    SELF_PLAY_SCENARIO,
)


@dataclass(frozen=True)
class CurriculumStage:
    """One curriculum stage and its train.py argv."""

    index: int
    scenario: ScenarioId
    output_dir: Path
    argv: list[str]


def build_curriculum_stages(
    *,
    output_root: Path,
    episodes_per_stage: int,
    max_opponents: int,
    reward_policy: str,
    round_length_seconds: float,
    initial_model: Path | None = None,
    stages: tuple[ScenarioId, ...] = DEFAULT_STAGES,
) -> list[CurriculumStage]:
    """Build train.py argv for each curriculum stage."""
    if episodes_per_stage <= 0:
        raise ValueError("episodes_per_stage must be positive")
    if max_opponents <= 0:
        raise ValueError("max_opponents must be positive")

    planned: list[CurriculumStage] = []
    previous_model = initial_model
    for index, scenario in enumerate(stages, start=1):
        stage_output_dir = output_root / f"{index:02d}-{scenario}"
        argv = [
            "--episodes",
            str(episodes_per_stage),
            "--max-opponents",
            str(max_opponents),
            "--scenario",
            scenario,
            "--reward-policy",
            reward_policy,
            "--round-length-seconds",
            str(round_length_seconds),
            "--output-dir",
            str(stage_output_dir),
        ]
        if previous_model is not None:
            argv.extend(["--init-model", str(previous_model)])
        if scenario == SELF_PLAY_SCENARIO:
            if previous_model is None:
                raise ValueError("self_play stage requires a previous checkpoint")
            argv.extend(["--opponent-model", str(previous_model)])

        planned.append(
            CurriculumStage(
                index=index,
                scenario=scenario,
                output_dir=stage_output_dir,
                argv=argv,
            )
        )
        previous_model = stage_output_dir / "arenafighter-v0_best.pt"

    return planned


def _build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="training.curriculum")
    parser.add_argument("--episodes-per-stage", type=int, default=250)
    parser.add_argument("--max-opponents", type=int, default=1)
    parser.add_argument("--reward-policy", default="score_boundary_potential")
    parser.add_argument("--round-length-seconds", type=float, default=30.0)
    parser.add_argument("--output-root", default=None)
    parser.add_argument("--init-model", default=None)
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Print planned training commands without executing them.",
    )
    return parser


def main(argv: list[str] | None = None) -> None:
    logging.basicConfig(
        level=logging.INFO, format="%(levelname)s %(name)s: %(message)s"
    )
    args = _build_arg_parser().parse_args(argv)
    output_root = Path(args.output_root or _default_output_root())
    initial_model = Path(args.init_model) if args.init_model is not None else None
    stages = build_curriculum_stages(
        output_root=output_root,
        episodes_per_stage=args.episodes_per_stage,
        max_opponents=args.max_opponents,
        reward_policy=args.reward_policy,
        round_length_seconds=args.round_length_seconds,
        initial_model=initial_model,
    )

    for stage in stages:
        command = "python -m training.train " + " ".join(stage.argv)
        if args.dry_run:
            logger.info(command)
            continue
        from training import train

        logger.info(f"Starting curriculum stage {stage.index}: {stage.scenario}")
        train.main(stage.argv)


def _default_output_root() -> str:
    timestamp = datetime.now(UTC).strftime("%Y%m%d-%H%M%S")
    return str(DEFAULT_OUTPUT_ROOT / timestamp)


if __name__ == "__main__":
    main()

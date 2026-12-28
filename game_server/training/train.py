"""Training entry point — runs ArenaReinforceTrainer on matches and drills.

Usage:
    python -m training.train --episodes 1000
"""

from __future__ import annotations

import argparse
import logging
import math
from datetime import UTC, datetime
from importlib.metadata import version
from pathlib import Path
from uuid import uuid4

import gymnasium as gym
from rl_sandbox.envs.registry import EnvSpec
from rl_sandbox.models.training import TrainingConfig as AlgoConfig
from rl_sandbox.training.reinforce import (
    EVAL_EPISODE_COUNT,
    EVAL_INTERVAL_EPISODES,
)

import training  # registers ArenaFighter-v0
from app.room.config import SimulationConfig
from training.config import TrainingConfig as ArenaConfig
from training.diagnostics import DecisionBuffer
from training.dodge_env import COMPLETION_BONUS, SURVIVAL_REWARD
from training.live import LivePublisher
from training.persistence import RecordingWriter, RunManifest
from training.recording import EpisodeRecorder, RecordingWrapper
from training.reinforce import ArenaReinforceTrainer
from training.scenario import ArenaScenario, corner_spawn
from training.tasks import EscapeCorner

logger = logging.getLogger(__name__)

DEFAULT_OUTPUT_DIR = "./models"
SOLVED_REWARD_THRESHOLD = 10.0


def _positive_count(value: str) -> int:
    try:
        count = int(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError("expected a positive integer") from exc
    if count < 1:
        raise argparse.ArgumentTypeError("expected a positive integer")
    return count


def _eval_interval(value: str) -> int | None:
    if value.lower() == "none":
        return None
    return _positive_count(value)


def _build_arg_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="training.train")
    p.add_argument("--episodes", type=_positive_count, default=1000)
    p.add_argument(
        "--episodes-per-batch",
        type=_positive_count,
        default=1,
        help="Training games per return normalization and optimizer update (default 1).",
    )
    p.add_argument(
        "--eval-interval",
        type=_eval_interval,
        default=EVAL_INTERVAL_EPISODES,
        metavar="N|none",
        help="Evaluate every N training episodes (default: %(default)s). Use 'none' to disable periodic evaluation.",
    )
    p.add_argument(
        "--eval-episodes",
        type=_positive_count,
        default=EVAL_EPISODE_COUNT,
        metavar="N",
        help="Games per evaluation batch (default: %(default)s).",
    )
    p.add_argument(
        "--final-eval",
        action=argparse.BooleanOptionalAction,
        default=True,
        help="Run a separate final evaluation even at an interval boundary (enabled by default).",
    )
    p.add_argument(
        "--record-every",
        type=_positive_count,
        metavar="N",
        help="Save every Nth training game under OUTPUT_DIR/runs.",
    )
    p.add_argument(
        "--record-evaluations",
        action="store_true",
        help="Save all periodic and final evaluation games.",
    )
    p.add_argument("--lr", type=float, default=5e-4)
    p.add_argument(
        "--movement-entropy-weight",
        type=float,
        default=0.0,
        help="Encourage exploration across the nine movement choices (default 0).",
    )
    p.add_argument("--gamma", type=float, default=0.99)
    p.add_argument("--hidden-size", type=int, default=128)
    p.add_argument("--output-dir", type=str, default=DEFAULT_OUTPUT_DIR)
    p.add_argument(
        "--init-model",
        type=str,
        default=None,
        help="Path to a .pt checkpoint to warm-start training from.",
    )
    p.add_argument(
        "--max-opponents", type=int, help="Defaults to the scenario bot count or one."
    )
    p.add_argument("--scenario", help="Use 'corner' or a path to a scenario JSON file.")
    p.add_argument(
        "--task",
        choices=["escape-corner", *training.DODGE_TASKS],
        help="Default: normal match scoring.",
    )
    p.add_argument(
        "--action-repeat", type=int, help="Simulation ticks per movement decision"
    )
    p.add_argument(
        "--random-start", action=argparse.BooleanOptionalAction, default=None
    )
    p.add_argument(
        "--max-turn-rate", type=float, help="Homing speed limit in radians/second"
    )
    p.add_argument(
        "--danger-weight", type=float, help="Homing danger shaping weight (default 0)"
    )
    p.add_argument(
        "--wall-penalty",
        type=float,
        help="Pursuit penalty per nearby wall (default 0.005)",
    )
    p.add_argument(
        "--spawn-interval", type=float, help="Dodge seconds between shots (default 0.5)"
    )
    p.add_argument(
        "--spawn-distance", type=float, help="Dodge launch distance (default 600)"
    )
    p.add_argument(
        "--projectile-speed",
        type=float,
        help="Speed in units/second (400 in pursuit, otherwise 800)",
    )
    p.add_argument(
        "--aim-std-degrees",
        type=float,
        help="Dodge Gaussian standard deviation (default 10)",
    )
    p.add_argument(
        "--difficulty",
        type=str,
        default=None,
        choices=["easy", "medium", "hard"],
        help="Opponent difficulty (all bots get the same profile).",
    )
    p.add_argument(
        "--round-length-seconds",
        type=float,
        default=None,
        help="Round duration in seconds (10 for dodge, 30 otherwise).",
    )
    p.add_argument(
        "--opponent-model",
        type=str,
        default=None,
        help=(
            "Path to a checkpoint used as a frozen RL opponent. "
            "If omitted, heuristic bots are used."
        ),
    )
    p.add_argument(
        "--live",
        action="store_true",
        help="Allow local viewers to request a lossy preview at up to 15 FPS.",
    )
    p.add_argument(
        "--diagnostics",
        action="store_true",
        help="Include observations and policy probabilities in recorded or live decisions.",
    )
    return p


def _create_writer(
    args: argparse.Namespace,
    arena_config: ArenaConfig,
    algo_config: AlgoConfig,
    spec: EnvSpec,
) -> RecordingWriter:
    manifest = RunManifest(
        schema_version=1,
        run_id=uuid4().hex,
        created_at=datetime.now(UTC),
        arena_version=version("arena-game-server"),
        rl_sandbox_version=version("rl-sandbox"),
        arena=arena_config.model_copy(
            update={"simulation": arena_config.resolved_simulation()}
        ),
        algorithm=algo_config,
        movement_entropy_weight=args.movement_entropy_weight,
        episodes_per_batch=args.episodes_per_batch,
        environment=spec,
        init_model=args.init_model,
        eval_interval=args.eval_interval,
        eval_episodes=args.eval_episodes,
        final_eval=args.final_eval,
        live=args.live,
        diagnostics=args.diagnostics,
        record_every=args.record_every,
        record_evaluations=args.record_evaluations,
    )
    return RecordingWriter(Path(args.output_dir) / "runs", manifest)


def _make_env(args: argparse.Namespace, parser: argparse.ArgumentParser) -> gym.Env:
    dodge_options = {
        "action_repeat": args.action_repeat,
        "random_start": args.random_start,
        "max_turn_rate": args.max_turn_rate,
        "danger_weight": args.danger_weight,
        "wall_penalty": args.wall_penalty,
        "spawn_interval": args.spawn_interval,
        "spawn_distance": args.spawn_distance,
        "projectile_speed": args.projectile_speed,
        "aim_std_degrees": args.aim_std_degrees,
    }
    options = {key: value for key, value in dodge_options.items() if value is not None}
    if args.task in training.DODGE_TASKS:
        if args.task != "homing-dodge" and (
            args.max_turn_rate is not None or args.danger_weight is not None
        ):
            parser.error(
                "--max-turn-rate and --danger-weight require --task homing-dodge"
            )
        if args.task != "pursuit" and args.wall_penalty is not None:
            parser.error("--wall-penalty requires --task pursuit")
        if args.task == "pursuit" and (
            args.spawn_interval is not None or args.aim_std_degrees is not None
        ):
            parser.error("Pursuit has a single shot with continuous exact aim")
        if args.scenario or args.opponent_model or args.difficulty:
            parser.error("Dodge runs without a starting layout or opponent bots")
        if args.round_length_seconds is not None:
            options["duration_seconds"] = args.round_length_seconds
        if args.max_opponents is not None:
            options["max_opponents"] = args.max_opponents
        try:
            return gym.make(
                training.DODGE_TASKS[args.task], gamma=args.gamma, **options
            )
        except ValueError as exc:
            parser.error(str(exc))
    if options:
        parser.error("Dodge settings require --task dodge, homing-dodge or pursuit")
    try:
        config = _arena_config(args)
    except (ValueError, OSError) as exc:
        parser.error(str(exc))
    else:
        return gym.make(training.ARENA_ENV_ID, config=config)


def _arena_config(args: argparse.Namespace) -> ArenaConfig:
    scenario = None
    if args.scenario == "corner":
        scenario = corner_spawn()
    elif args.scenario:
        scenario = ArenaScenario.model_validate_json(Path(args.scenario).read_bytes())
    if args.task and scenario is None:
        raise ValueError(
            "--task escape-corner needs --scenario corner or a custom layout"
        )

    capacity = args.max_opponents
    if capacity is None:
        capacity = len(scenario.opponents) if scenario else 1
    bot_count = len(scenario.opponents) if scenario else capacity
    if bot_count > capacity:
        raise ValueError("--max-opponents is too small for this scenario")

    duration = 30.0 if args.round_length_seconds is None else args.round_length_seconds
    simulation = SimulationConfig()
    return ArenaConfig(
        simulation=simulation,
        scenario=scenario,
        task=EscapeCorner() if args.task else None,
        max_opponents=capacity,
        opponent_difficulties=(args.difficulty or "easy",) * bot_count,
        round_length_seconds=duration,
        max_ticks_per_episode=int((duration + 1) * simulation.tick_hz),
        opponent_model_path=args.opponent_model,
    )


def main(
    argv: list[str] | None = None, *, recorder: EpisodeRecorder | None = None
) -> None:
    logging.basicConfig(
        level=logging.INFO, format="%(levelname)s %(name)s: %(message)s"
    )
    parser = _build_arg_parser()
    args = parser.parse_args(argv)
    if (
        not math.isfinite(args.movement_entropy_weight)
        or args.movement_entropy_weight < 0
    ):
        parser.error("--movement-entropy-weight must be finite and non-negative")
    capture = args.live or args.record_every is not None or args.record_evaluations
    if args.diagnostics and not (capture or recorder is not None):
        parser.error(
            "--diagnostics needs --record-every, --record-evaluations or --live"
        )
    decisions = DecisionBuffer() if args.diagnostics else None

    env = _make_env(args, parser)
    arena_config: ArenaConfig = env.get_wrapper_attr("config")
    # Checkpoints share the combat observation/action contract across drills.
    repeat = arena_config.dodge.action_repeat if arena_config.dodge else 1
    ticks = arena_config.max_ticks_per_episode
    threshold = SOLVED_REWARD_THRESHOLD
    if arena_config.dodge is not None:
        # The trainer totals block rewards. Discount within each block, including
        # the completion bonus on the final tick of a potentially partial block.
        threshold = (
            COMPLETION_BONUS * args.gamma ** ((ticks - 1) % repeat)
            + SURVIVAL_REWARD * sum(args.gamma ** (i % repeat) for i in range(ticks))
            - 1e-9
        )
    spec = EnvSpec(
        env_id=training.ARENA_ENV_ID,
        physics_tick_s=arena_config.dt * repeat,
        solved_reward_threshold=threshold,
        default_max_steps=(ticks + repeat - 1) // repeat,
    )
    algo_config = AlgoConfig(
        num_episodes=args.episodes,
        gamma=args.gamma**repeat,
        learning_rate=args.lr,
        hidden_size=args.hidden_size,
    )
    writer = None
    if capture:
        if recorder is not None:
            raise ValueError("Choose either CLI recording or a supplied recorder")
        writer = _create_writer(args, arena_config, algo_config, spec)
        recorder = EpisodeRecorder(
            record_every=args.record_every,
            record_evaluations=args.record_evaluations,
            on_episode=writer.write_episode,
        )
        logger.info("Recording games in %s", writer.directory)

    if recorder is not None:
        live = LivePublisher(writer.directory) if args.live and writer else None
        env = RecordingWrapper(env, recorder, live=live, decisions=decisions)

    trainer = ArenaReinforceTrainer(
        env=env,
        config=algo_config,
        spec=spec,
        movement_entropy_weight=args.movement_entropy_weight,
        episodes_per_batch=args.episodes_per_batch,
    )

    if args.init_model is not None:
        init_path = Path(args.init_model)
        if not init_path.is_file():
            raise FileNotFoundError(f"--init-model path does not exist: {init_path}")
        trainer.load_model(init_path)
        logger.info(f"Warm-starting from {init_path}")

    logger.info(
        f"Training REINFORCE on {spec.env_id} for {args.episodes} episodes "
        f"(task={args.task or 'match'}, opponents={len(arena_config.opponent_difficulties)}, "
        f"round={arena_config.round_length_seconds}s)..."
    )
    result = trainer.train(
        eval_interval=args.eval_interval,
        eval_episodes=args.eval_episodes,
        final_eval=args.final_eval,
        on_decision=decisions.capture if decisions is not None else None,
    )

    if writer is not None:
        writer.write_metrics(result)

    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    model_path = output_dir / f"{spec.env_id.lower()}_best.pt"
    trainer.save_model(model_path)

    logger.info(
        f"Training complete. Final avg reward: {result.final_avg_reward:.3f}, "
        f"solved={result.solved}. Model saved to {model_path}"
    )
    env.close()


if __name__ == "__main__":
    main()

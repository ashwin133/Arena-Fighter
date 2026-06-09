"""Training entry point — drives rl_sandbox.ReinforceTrainer against ArenaEnv.

Usage:
    python -m training.train --episodes 1000
"""

from __future__ import annotations

import argparse
import logging
from pathlib import Path

import gymnasium as gym
from rl_sandbox.envs.registry import EnvSpec
from rl_sandbox.models.training import TrainingConfig as AlgoConfig
from rl_sandbox.training.reinforce import ReinforceTrainer

import training  # registers ArenaFighter-v0
from training.config import TrainingConfig as ArenaConfig
from training.rewards import SUPPORTED_REWARD_POLICIES
from training.scenarios import SUPPORTED_SCENARIOS

logger = logging.getLogger(__name__)

DEFAULT_OUTPUT_DIR = "./models"
SOLVED_REWARD_THRESHOLD = 10.0


def _build_arg_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="training.train")
    p.add_argument("--episodes", type=int, default=1000)
    p.add_argument("--lr", type=float, default=5e-4)
    p.add_argument("--gamma", type=float, default=0.99)
    p.add_argument("--hidden-size", type=int, default=128)
    p.add_argument("--output-dir", type=str, default=DEFAULT_OUTPUT_DIR)
    p.add_argument(
        "--init-model",
        type=str,
        default=None,
        help="Path to a .pt checkpoint to warm-start training from.",
    )
    p.add_argument("--max-opponents", type=int, default=1)
    p.add_argument(
        "--scenario",
        choices=list(SUPPORTED_SCENARIOS),
        default="combat_easy",
        help="Training scenario/curriculum stage.",
    )
    p.add_argument(
        "--reward-policy",
        choices=list(SUPPORTED_REWARD_POLICIES),
        default="score_boundary",
        help="Named reward policy used during training.",
    )
    p.add_argument("--boundary-penalty-scale", type=float, default=0.2)
    p.add_argument("--boundary-zone-fraction", type=float, default=0.15)
    p.add_argument("--threat-penalty-scale", type=float, default=0.05)
    p.add_argument("--potential-shaping-scale", type=float, default=0.1)
    p.add_argument("--threat-horizon-seconds", type=float, default=1.5)
    p.add_argument("--potential-gamma", type=float, default=0.99)
    p.add_argument(
        "--difficulty",
        type=str,
        default="easy",
        choices=["easy", "medium", "hard"],
        help="Opponent difficulty (all bots get the same profile).",
    )
    p.add_argument(
        "--round-length-seconds",
        type=float,
        default=30.0,
        help="Round duration; episode ends when the round transitions out of ACTIVE.",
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
    return p


def main(argv: list[str] | None = None) -> None:
    logging.basicConfig(
        level=logging.INFO, format="%(levelname)s %(name)s: %(message)s"
    )
    args = _build_arg_parser().parse_args(argv)

    arena_config = ArenaConfig(
        max_opponents=args.max_opponents,
        opponent_difficulties=tuple([args.difficulty] * args.max_opponents),
        round_length_seconds=args.round_length_seconds,
        max_ticks_per_episode=int(args.round_length_seconds * 60) + 60,
        opponent_model_path=args.opponent_model,
        reward_policy=args.reward_policy,
        boundary_penalty_scale=args.boundary_penalty_scale,
        boundary_zone_fraction=args.boundary_zone_fraction,
        threat_penalty_scale=args.threat_penalty_scale,
        potential_shaping_scale=args.potential_shaping_scale,
        threat_horizon_seconds=args.threat_horizon_seconds,
        potential_gamma=args.potential_gamma,
        scenario=args.scenario,
    )

    spec = EnvSpec(
        env_id=training.ARENA_ENV_ID,
        physics_tick_s=arena_config.dt,
        solved_reward_threshold=SOLVED_REWARD_THRESHOLD,
        default_max_steps=arena_config.max_ticks_per_episode,
    )
    algo_config = AlgoConfig(
        num_episodes=args.episodes,
        gamma=args.gamma,
        learning_rate=args.lr,
        hidden_size=args.hidden_size,
    )
    env: gym.Env = gym.make(training.ARENA_ENV_ID, config=arena_config)

    trainer = ReinforceTrainer(env=env, config=algo_config, spec=spec)

    if args.init_model is not None:
        init_path = Path(args.init_model)
        if not init_path.is_file():
            raise FileNotFoundError(f"--init-model path does not exist: {init_path}")
        trainer.load_model(init_path)
        logger.info(f"Warm-starting from {init_path}")

    logger.info(
        f"Training REINFORCE on {spec.env_id} for {args.episodes} episodes "
        f"(opponents={args.max_opponents}x{args.difficulty}, "
        f"round={args.round_length_seconds}s)..."
    )
    result = trainer.train()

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

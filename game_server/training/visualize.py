"""Live visualization entry point.

Connects a trained REINFORCE policy to a running game server as a normal
player. The browser client sees the agent in the lobby alongside humans
and heuristic bots.

Usage:
    python -m training.visualize \
        --model ./models/arenafighter-v0_best.pt \
        --lobby-id solo \
        --email test@example.com \
        --password ******
"""

from __future__ import annotations

import argparse
import asyncio
import logging
from pathlib import Path

from rl_sandbox.policy.reinforce import ReinforcePolicy

import training  # registers env id constant
from training.config import TrainingConfig
from training.observation import ObservationBuilder
from training.ws_client import VisualizationClient, login_and_create_run

logger = logging.getLogger(__name__)


def _build_arg_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="training.visualize")
    p.add_argument("--model", type=str, required=True)
    p.add_argument("--lobby-id", type=str, required=True)
    p.add_argument("--email", type=str, required=True)
    p.add_argument("--password", type=str, required=True)
    p.add_argument("--api-base-url", type=str, default="http://localhost:8080")
    p.add_argument("--ws-base-url", type=str, default="ws://localhost:8080")
    p.add_argument("--max-messages", type=int, default=None)
    p.add_argument("--max-opponents", type=int, default=5)
    p.add_argument("--max-projectiles", type=int, default=10)
    return p


async def _run(args: argparse.Namespace) -> None:
    _, run_config = await login_and_create_run(
        args.api_base_url, args.email, args.password, args.lobby_id
    )
    logger.info(f"Created run {run_config.run_id} via {args.api_base_url}")

    arena_config = TrainingConfig(
        max_opponents=args.max_opponents,
        max_projectiles=args.max_projectiles,
    )
    obs_builder = ObservationBuilder(
        max_opponents=arena_config.max_opponents,
        max_projectiles=arena_config.max_projectiles,
        arena_width=arena_config.simulation.arena.width,
        arena_height=arena_config.simulation.arena.height,
        max_ticks_per_episode=arena_config.max_ticks_per_episode,
        max_projectile_speed=arena_config.simulation.combat.projectile_speed,
    )
    policy = ReinforcePolicy.load(
        Path(args.model), expected_env_id=training.ARENA_ENV_ID
    )

    ws_url = f"{args.ws_base_url}{run_config.ws_path}"
    logger.info(f"Connecting to {ws_url}")
    client = VisualizationClient(
        ws_url=ws_url,
        run_config=run_config,
        policy=policy,
        obs_builder=obs_builder,
    )
    await client.run(max_messages=args.max_messages)


def main(argv: list[str] | None = None) -> None:
    logging.basicConfig(
        level=logging.INFO, format="%(levelname)s %(name)s: %(message)s"
    )
    args = _build_arg_parser().parse_args(argv)
    asyncio.run(_run(args))


if __name__ == "__main__":
    main()

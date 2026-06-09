"""Reward-independent checkpoint evaluation for ArenaFighter-v0."""

from __future__ import annotations

import argparse
import csv
import json
import logging
import math
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Protocol

import numpy as np
from gymnasium import spaces

import training
from app.game_objects.player import Player
from training.arena_env import RL_AGENT_ID, ArenaEnv
from training.config import TrainingConfig
from training.debug_replay import build_debug_frame, write_debug_episode
from training.projectile_threat import analyze_projectile_threat

logger = logging.getLogger(__name__)

DEFAULT_OUTPUT_ROOT = Path("models/evaluations")
STATIONARY_SPEED_THRESHOLD = 1.0
THREAT_HORIZON_SECONDS = 1.5


class ActionPolicy(Protocol):
    """Minimal policy protocol used by the evaluator."""

    def choose_action(self, action_space: spaces.Space[Any], obs: np.ndarray) -> int: ...


@dataclass(frozen=True)
class EvaluationConfig:
    """Configuration for one evaluation run."""

    model_path: str
    output_dir: str
    episodes: int = 100
    seed_start: int = 10_000
    seeds: tuple[int, ...] = ()
    max_opponents: int = 1
    max_projectiles: int = 15
    difficulty: str = "easy"
    round_length_seconds: float = 30.0
    opponent_model_path: str | None = None
    debug_replay_episodes: int = 0

    def seed_list(self) -> list[int]:
        return build_seed_list(
            episodes=self.episodes,
            seed_start=self.seed_start,
            explicit_seeds=self.seeds,
        )

    def arena_config(self) -> TrainingConfig:
        opponent_difficulties = tuple([self.difficulty] * self.max_opponents)
        return TrainingConfig(
            max_opponents=self.max_opponents,
            max_projectiles=self.max_projectiles,
            opponent_difficulties=opponent_difficulties,
            round_length_seconds=self.round_length_seconds,
            max_ticks_per_episode=int(self.round_length_seconds * 60) + 60,
            opponent_model_path=self.opponent_model_path,
        )


@dataclass(frozen=True)
class EpisodeMetrics:
    """Reward-independent metrics for one evaluation episode."""

    episode_index: int
    seed: int
    ticks: int
    elapsed_seconds: float
    final_agent_score: int
    best_opponent_score: int
    score_differential: int
    hits_landed: int
    hits_taken: int
    shots_fired: int
    boundary_ticks: int
    corner_ticks: int
    stationary_ticks: int
    threats_seen: int
    threats_hit: int
    threats_dodged: int
    min_time_to_impact_seconds: float
    mean_closest_approach_distance: float
    terminated: bool
    truncated: bool

    @property
    def minutes(self) -> float:
        return self.elapsed_seconds / 60.0

    @property
    def boundary_time_fraction(self) -> float:
        if self.ticks <= 0:
            return 0.0
        return float(self.boundary_ticks) / float(self.ticks)

    @property
    def corner_time_fraction(self) -> float:
        if self.ticks <= 0:
            return 0.0
        return float(self.corner_ticks) / float(self.ticks)

    @property
    def stationary_time_fraction(self) -> float:
        if self.ticks <= 0:
            return 0.0
        return float(self.stationary_ticks) / float(self.ticks)

    @property
    def dodge_success_rate(self) -> float:
        if self.threats_seen <= 0:
            return 0.0
        return float(self.threats_dodged) / float(self.threats_seen)

    def to_row(self) -> dict[str, int | float | bool]:
        return {
            **asdict(self),
            "boundary_time_fraction": self.boundary_time_fraction,
            "corner_time_fraction": self.corner_time_fraction,
            "stationary_time_fraction": self.stationary_time_fraction,
            "dodge_success_rate": self.dodge_success_rate,
        }


class EpisodeMetricCollector:
    """Collect fixed gameplay metrics from an ArenaEnv episode."""

    def __init__(
        self,
        *,
        episode_index: int,
        seed: int,
        arena_width: float,
        arena_height: float,
        dt: float,
        boundary_zone_fraction: float,
        projectile_hit_radius: float,
        threat_horizon_seconds: float = THREAT_HORIZON_SECONDS,
    ) -> None:
        self._episode_index = episode_index
        self._seed = seed
        self._arena_width = arena_width
        self._arena_height = arena_height
        self._dt = dt
        self._projectile_hit_radius = projectile_hit_radius
        self._threat_horizon_seconds = threat_horizon_seconds
        self._boundary_zone_width = (
            min(arena_width, arena_height) * boundary_zone_fraction
        )
        self._ticks = 0
        self._hits_landed = 0
        self._hits_taken = 0
        self._shots_fired = 0
        self._boundary_ticks = 0
        self._corner_ticks = 0
        self._stationary_ticks = 0
        self._threats_hit = 0
        self._threats_dodged = 0
        self._threat_ids_seen: set[str] = set()
        self._active_threat_ids: set[str] = set()
        self._resolved_threat_ids: set[str] = set()
        self._time_to_impact_values: list[float] = []
        self._closest_approach_values: list[float] = []
        self._prev_agent_score = 0
        self._seen_projectiles: set[str] = set()

    def start(self, env: ArenaEnv) -> None:
        agent = _agent(env)
        self._prev_agent_score = agent.score if agent is not None else 0
        self._seen_projectiles = _projectile_ids(env)

    def observe_step(self, env: ArenaEnv) -> None:
        self._ticks += 1
        agent = _agent(env)
        if agent is None:
            return

        hits_taken_delta = self._observe_score(agent)
        self._observe_position(agent)
        self._observe_projectiles(env)
        self._observe_threats(env, agent, hits_taken_delta=hits_taken_delta)

    def finish(
        self, env: ArenaEnv, *, terminated: bool, truncated: bool
    ) -> EpisodeMetrics:
        agent = _agent(env)
        agent_score = agent.score if agent is not None else self._prev_agent_score
        best_opponent_score = _best_opponent_score(env)
        return EpisodeMetrics(
            episode_index=self._episode_index,
            seed=self._seed,
            ticks=self._ticks,
            elapsed_seconds=float(self._ticks) * self._dt,
            final_agent_score=agent_score,
            best_opponent_score=best_opponent_score,
            score_differential=agent_score - best_opponent_score,
            hits_landed=self._hits_landed,
            hits_taken=self._hits_taken,
            shots_fired=self._shots_fired,
            boundary_ticks=self._boundary_ticks,
            corner_ticks=self._corner_ticks,
            stationary_ticks=self._stationary_ticks,
            threats_seen=len(self._threat_ids_seen),
            threats_hit=self._threats_hit,
            threats_dodged=self._threats_dodged,
            min_time_to_impact_seconds=min(self._time_to_impact_values, default=0.0),
            mean_closest_approach_distance=_mean_or_zero(
                self._closest_approach_values
            ),
            terminated=terminated,
            truncated=truncated,
        )

    def _observe_score(self, agent: Player) -> int:
        delta = agent.score - self._prev_agent_score
        hits_taken_delta = 0
        if delta > 0:
            self._hits_landed += delta
        elif delta < 0:
            hits_taken_delta = -delta
            self._hits_taken += hits_taken_delta
        self._prev_agent_score = agent.score
        return hits_taken_delta

    def _observe_position(self, agent: Player) -> None:
        if self._is_in_boundary_zone(agent):
            self._boundary_ticks += 1
        if self._is_in_corner_zone(agent):
            self._corner_ticks += 1
        if math.hypot(agent.vel_x, agent.vel_y) <= STATIONARY_SPEED_THRESHOLD:
            self._stationary_ticks += 1

    def _observe_projectiles(self, env: ArenaEnv) -> None:
        state = env._state
        if state is None:
            return
        for projectile in state.projectiles:
            if projectile.projectile_id in self._seen_projectiles:
                continue
            self._seen_projectiles.add(projectile.projectile_id)
            if projectile.owner_id == RL_AGENT_ID:
                self._shots_fired += 1

    def _observe_threats(
        self,
        env: ArenaEnv,
        agent: Player,
        *,
        hits_taken_delta: int,
    ) -> None:
        state = env._state
        if state is None:
            return

        current_projectile_ids = {p.projectile_id for p in state.projectiles}
        current_threat_ids: set[str] = set()
        for projectile in state.projectiles:
            if projectile.owner_id == RL_AGENT_ID:
                continue
            threat = analyze_projectile_threat(
                projectile_id=projectile.projectile_id,
                owner_id=projectile.owner_id,
                agent_x=agent.x,
                agent_y=agent.y,
                agent_vel_x=agent.vel_x,
                agent_vel_y=agent.vel_y,
                projectile_x=projectile.x,
                projectile_y=projectile.y,
                projectile_vel_x=projectile.vx,
                projectile_vel_y=projectile.vy,
                hit_radius=self._projectile_hit_radius,
                horizon_seconds=self._threat_horizon_seconds,
            )
            if not threat.is_threat:
                continue
            current_threat_ids.add(threat.projectile_id)
            if threat.projectile_id not in self._resolved_threat_ids:
                self._threat_ids_seen.add(threat.projectile_id)
            if threat.time_to_impact is not None:
                self._time_to_impact_values.append(threat.time_to_impact)
            self._closest_approach_values.append(threat.closest_approach_distance)

        previously_active = self._active_threat_ids - self._resolved_threat_ids
        inactive_threats = previously_active - current_threat_ids
        disappeared_threats = previously_active - current_projectile_ids
        hit_candidates = list(disappeared_threats)
        for projectile_id in hit_candidates[:hits_taken_delta]:
            self._threats_hit += 1
            self._resolved_threat_ids.add(projectile_id)

        dodge_candidates = inactive_threats - self._resolved_threat_ids
        self._threats_dodged += len(dodge_candidates)
        self._resolved_threat_ids.update(dodge_candidates)
        self._active_threat_ids = current_threat_ids - self._resolved_threat_ids

    def _is_in_boundary_zone(self, agent: Player) -> bool:
        return (
            min(
                agent.x,
                self._arena_width - agent.x,
                agent.y,
                self._arena_height - agent.y,
            )
            < self._boundary_zone_width
        )

    def _is_in_corner_zone(self, agent: Player) -> bool:
        near_x = (
            agent.x < self._boundary_zone_width
            or self._arena_width - agent.x < self._boundary_zone_width
        )
        near_y = (
            agent.y < self._boundary_zone_width
            or self._arena_height - agent.y < self._boundary_zone_width
        )
        return near_x and near_y


def build_seed_list(
    *, episodes: int, seed_start: int, explicit_seeds: tuple[int, ...] = ()
) -> list[int]:
    """Return the deterministic evaluation seed list."""
    if episodes <= 0:
        raise ValueError("episodes must be positive")
    if explicit_seeds:
        return list(explicit_seeds[:episodes])
    return [seed_start + idx for idx in range(episodes)]


def aggregate_episodes(episodes: list[EpisodeMetrics]) -> dict[str, float | int]:
    """Aggregate per-episode metrics into a stable summary."""
    if not episodes:
        raise ValueError("at least one episode is required")

    total_seconds = sum(ep.elapsed_seconds for ep in episodes)
    total_minutes = total_seconds / 60.0
    if total_minutes <= 0.0:
        total_minutes = 1.0 / 60.0

    return {
        "episodes": len(episodes),
        "total_seconds": total_seconds,
        "mean_survival_time_seconds": _mean(
            [ep.elapsed_seconds for ep in episodes]
        ),
        "mean_score_differential": _mean(
            [float(ep.score_differential) for ep in episodes]
        ),
        "mean_final_agent_score": _mean(
            [float(ep.final_agent_score) for ep in episodes]
        ),
        "hits_landed_per_minute": sum(ep.hits_landed for ep in episodes)
        / total_minutes,
        "hits_taken_per_minute": sum(ep.hits_taken for ep in episodes)
        / total_minutes,
        "shots_fired_per_minute": sum(ep.shots_fired for ep in episodes)
        / total_minutes,
        "threats_seen": sum(ep.threats_seen for ep in episodes),
        "threats_hit": sum(ep.threats_hit for ep in episodes),
        "threats_dodged": sum(ep.threats_dodged for ep in episodes),
        "dodge_success_rate": _safe_ratio(
            numerator=sum(ep.threats_dodged for ep in episodes),
            denominator=sum(ep.threats_seen for ep in episodes),
        ),
        "min_time_to_impact_seconds": min(
            [
                ep.min_time_to_impact_seconds
                for ep in episodes
                if ep.min_time_to_impact_seconds > 0.0
            ],
            default=0.0,
        ),
        "mean_closest_approach_distance": _mean_or_zero(
            [
                ep.mean_closest_approach_distance
                for ep in episodes
                if ep.mean_closest_approach_distance > 0.0
            ]
        ),
        "mean_boundary_time_fraction": _mean(
            [ep.boundary_time_fraction for ep in episodes]
        ),
        "mean_corner_time_fraction": _mean(
            [ep.corner_time_fraction for ep in episodes]
        ),
        "mean_stationary_time_fraction": _mean(
            [ep.stationary_time_fraction for ep in episodes]
        ),
        "terminated_episodes": sum(1 for ep in episodes if ep.terminated),
        "truncated_episodes": sum(1 for ep in episodes if ep.truncated),
    }


def evaluate_policy(
    *,
    policy: ActionPolicy,
    config: EvaluationConfig,
) -> tuple[list[EpisodeMetrics], dict[str, float | int]]:
    """Evaluate a policy against fixed gameplay metrics."""
    arena_config = config.arena_config()
    episode_metrics: list[EpisodeMetrics] = []

    for episode_index, seed in enumerate(config.seed_list()):
        env = ArenaEnv(config=arena_config)
        obs, _ = env.reset(seed=seed)
        env.action_space.seed(seed)
        collector = EpisodeMetricCollector(
            episode_index=episode_index,
            seed=seed,
            arena_width=arena_config.arena_width,
            arena_height=arena_config.arena_height,
            dt=arena_config.dt,
            boundary_zone_fraction=arena_config.boundary_zone_fraction,
            projectile_hit_radius=(
                env._combat.player_radius + env._combat.projectile_radius
            ),
        )
        collector.start(env)

        terminated = False
        truncated = False
        try:
            debug_frames: list[dict[str, Any]] = []
            while not (terminated or truncated):
                action = int(policy.choose_action(env.action_space, obs))
                obs, _, terminated, truncated, _ = env.step(action)
                collector.observe_step(env)
                if episode_index < config.debug_replay_episodes:
                    debug_frames.append(build_debug_frame(env))
        finally:
            episode_metrics.append(
                collector.finish(env, terminated=terminated, truncated=truncated)
            )
            if episode_index < config.debug_replay_episodes:
                write_debug_episode(
                    output_dir=Path(config.output_dir) / "debug",
                    episode_index=episode_index,
                    frames=debug_frames,
                )
            env.close()

    return episode_metrics, aggregate_episodes(episode_metrics)


def load_policy(model_path: Path) -> ActionPolicy:
    """Load a REINFORCE checkpoint policy."""
    if not model_path.is_file():
        raise FileNotFoundError(f"model path does not exist: {model_path}")
    from rl_sandbox.policy.reinforce import ReinforcePolicy

    return ReinforcePolicy.load(model_path, expected_env_id=training.ARENA_ENV_ID)


def write_outputs(
    *,
    output_dir: Path,
    config: EvaluationConfig,
    episodes: list[EpisodeMetrics],
    summary: dict[str, float | int],
) -> None:
    """Write evaluation artifacts to disk."""
    output_dir.mkdir(parents=True, exist_ok=True)
    config_payload = asdict(config)
    config_payload["seeds"] = list(config.seeds)
    (output_dir / "config.json").write_text(
        json.dumps(config_payload, indent=2, sort_keys=True),
        encoding="utf-8",
    )
    (output_dir / "summary.json").write_text(
        json.dumps(summary, indent=2, sort_keys=True),
        encoding="utf-8",
    )

    rows = [ep.to_row() for ep in episodes]
    with (output_dir / "episodes.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)


def _build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="training.evaluate")
    parser.add_argument("--model", required=True, help="Path to a .pt checkpoint")
    parser.add_argument("--output-dir", default=None)
    parser.add_argument("--episodes", type=int, default=100)
    parser.add_argument("--seed-start", type=int, default=10_000)
    parser.add_argument(
        "--seeds",
        default=None,
        help="Comma-separated explicit seed list; overrides --seed-start.",
    )
    parser.add_argument("--max-opponents", type=int, default=1)
    parser.add_argument("--max-projectiles", type=int, default=15)
    parser.add_argument(
        "--difficulty", choices=["easy", "medium", "hard"], default="easy"
    )
    parser.add_argument("--round-length-seconds", type=float, default=30.0)
    parser.add_argument("--opponent-model", default=None)
    parser.add_argument("--debug-replay-episodes", type=int, default=0)
    return parser


def main(argv: list[str] | None = None) -> None:
    logging.basicConfig(
        level=logging.INFO, format="%(levelname)s %(name)s: %(message)s"
    )
    args = _build_arg_parser().parse_args(argv)
    output_dir = args.output_dir or _default_output_dir()
    config = EvaluationConfig(
        model_path=args.model,
        output_dir=output_dir,
        episodes=args.episodes,
        seed_start=args.seed_start,
        seeds=_parse_seed_csv(args.seeds),
        max_opponents=args.max_opponents,
        max_projectiles=args.max_projectiles,
        difficulty=args.difficulty,
        round_length_seconds=args.round_length_seconds,
        opponent_model_path=args.opponent_model,
        debug_replay_episodes=args.debug_replay_episodes,
    )

    policy = load_policy(Path(config.model_path))
    episodes, summary = evaluate_policy(policy=policy, config=config)
    write_outputs(
        output_dir=Path(config.output_dir),
        config=config,
        episodes=episodes,
        summary=summary,
    )
    logger.info(f"Wrote evaluation artifacts to {config.output_dir}")
    logger.info(json.dumps(summary, indent=2, sort_keys=True))


def _agent(env: ArenaEnv) -> Player | None:
    if env._state is None:
        return None
    return env._state.players.get(RL_AGENT_ID)


def _best_opponent_score(env: ArenaEnv) -> int:
    if env._state is None:
        return 0
    scores = [
        player.score
        for player_id, player in env._state.players.items()
        if player_id != RL_AGENT_ID
    ]
    return max(scores, default=0)


def _projectile_ids(env: ArenaEnv) -> set[str]:
    if env._state is None:
        return set()
    return {projectile.projectile_id for projectile in env._state.projectiles}


def _mean(values: list[float]) -> float:
    return sum(values) / float(len(values))


def _mean_or_zero(values: list[float]) -> float:
    if not values:
        return 0.0
    return _mean(values)


def _safe_ratio(*, numerator: int, denominator: int) -> float:
    if denominator <= 0:
        return 0.0
    return float(numerator) / float(denominator)


def _parse_seed_csv(seed_csv: str | None) -> tuple[int, ...]:
    if seed_csv is None or seed_csv.strip() == "":
        return ()
    return tuple(int(part.strip()) for part in seed_csv.split(",") if part.strip())


def _default_output_dir() -> str:
    timestamp = datetime.now(UTC).strftime("%Y%m%d-%H%M%S")
    return str(DEFAULT_OUTPUT_ROOT / timestamp)


if __name__ == "__main__":
    main()

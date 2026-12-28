"""Normal matches and corner escape using the shared arena simulation."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import numpy as np

from app.game_objects.player import Player
from app.room.bot_models import BOT_PROFILES, BotControlStrategy
from app.room.bot_strategies import HeuristicBotStrategy
from training import ARENA_ENV_ID
from training.action_mapping import action_to_control
from training.base_arena_env import RL_AGENT_ID as RL_AGENT_ID
from training.base_arena_env import ArenaSnapshot as ArenaSnapshot
from training.base_arena_env import BaseArenaEnv
from training.config import TrainingConfig
from training.observation import ObservationBuilder
from training.rewards import compute_boundary_penalty, compute_step_reward
from training.rl_strategy import RLBotStrategy
from training.scenario import ArenaScenario
from training.tasks import EscapeCorner


def _build_bot_strategies(
    difficulties: tuple[str, ...],
    *,
    obs_builder: ObservationBuilder,
    opponent_model_path: str | None,
) -> list[BotControlStrategy]:
    if opponent_model_path is not None:
        model_path = Path(opponent_model_path)
        return [
            RLBotStrategy(
                model_path=model_path,
                env_id=ARENA_ENV_ID,
                obs_builder=obs_builder,
            )
            for _ in difficulties
        ]

    strategies: list[BotControlStrategy] = []
    for difficulty in difficulties:
        if difficulty not in BOT_PROFILES:
            raise ValueError(
                f"Unknown bot difficulty {difficulty!r}; "
                f"expected one of {list(BOT_PROFILES)}"
            )
        profile = BOT_PROFILES[difficulty]  # type: ignore[index]
        strategies.append(HeuristicBotStrategy(profile))
    return strategies


class ArenaEnv(BaseArenaEnv):
    def __init__(
        self,
        render_mode: str | None = None,
        config: TrainingConfig | None = None,
        *,
        scenario: ArenaScenario | None = None,
        task: EscapeCorner | None = None,
    ) -> None:
        if config is None and scenario is not None:
            config = TrainingConfig(
                max_opponents=len(scenario.opponents),
                opponent_difficulties=("easy",) * len(scenario.opponents),
            )
        config = config or TrainingConfig()
        self._task = task or config.task
        limit = config.max_ticks_per_episode
        if self._task is not None:
            limit = min(limit, self._task.max_ticks)
        super().__init__(
            config.model_copy(
                update={
                    "scenario": scenario or config.scenario,
                    "max_ticks_per_episode": limit,
                }
            ),
            render_mode=render_mode,
        )
        self._bot_strategies = _build_bot_strategies(
            self._config.opponent_difficulties,
            obs_builder=self._obs_builder,
            opponent_model_path=self._config.opponent_model_path,
        )
        self._prev_agent_score = 0

    def _setup_episode(self, agent: Player) -> None:
        if self._task is not None:
            self._task.validate_start(agent, self._arena)
        self._prev_agent_score = agent.score

    def step(self, action: int) -> tuple[np.ndarray, float, bool, bool, dict[str, Any]]:
        agent = self._agent
        previous_position = (agent.x, agent.y)
        terminated, truncated = self._advance(action_to_control(int(action)))
        info = self._build_info()

        if self._task is None:
            reward = self._match_reward(agent)
        else:
            reward, outcome = self._task.evaluate(agent, previous_position)
            terminated = terminated or outcome is not None
            if terminated or truncated:
                info["task_outcome"] = outcome or (
                    "round_end" if terminated else "timeout"
                )

        return self._build_observation(), reward, terminated, truncated, info

    def _match_reward(self, agent: Player) -> float:
        score_reward = compute_step_reward(self._prev_agent_score, agent.score)
        self._prev_agent_score = agent.score
        return score_reward + compute_boundary_penalty(
            x=agent.x,
            y=agent.y,
            arena_width=self._arena.width,
            arena_height=self._arena.height,
            boundary_zone_fraction=self._config.boundary_zone_fraction,
            boundary_penalty_scale=self._config.boundary_penalty_scale,
        )

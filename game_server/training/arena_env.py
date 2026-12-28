"""ArenaEnv — Gymnasium environment wrapping the arena simulation.

step() runs the same synchronous GameSimulation tick as RoomTicker. Episode terminates when the round transitions out of ACTIVE
(round timer expires) and truncates at max_ticks_per_episode.

The RL agent is a Player (is_bot=False) so RoundSystem.maybe_start_round
will lift the room into the ACTIVE phase. Bots are created from the
HeuristicBotStrategy profiles specified by TrainingConfig.opponent_difficulties.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import gymnasium as gym
import numpy as np
from gymnasium import spaces

from app.game_objects.player import Player
from app.protocol import PlayerSnapshot, ProjectileSnapshot
from app.room.bot_models import BOT_PROFILES, BotControlStrategy
from app.room.bot_strategies import HeuristicBotStrategy
from app.room.round_phase import RoundPhase
from app.room.simulation import GameSimulation
from app.room.state import GameState
from training.action_mapping import N_ACTIONS, action_to_control
from training.config import TrainingConfig
from training.observation import ObservationBuilder
from training.rewards import compute_boundary_penalty, compute_step_reward
from training.rl_strategy import RLBotStrategy
from training.scenario import ArenaScenario
from training.tasks import EscapeCorner

ARENA_ENV_ID = "ArenaFighter-v0"
RL_AGENT_ID = "rl-agent"


@dataclass(frozen=True, slots=True)
class ArenaSnapshot:
    """One visual frame, detached from the simulation and its clock."""

    tick: int
    elapsed_seconds: float
    phase: RoundPhase
    players: tuple[PlayerSnapshot, ...]
    projectiles: tuple[ProjectileSnapshot, ...]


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


class ArenaEnv(gym.Env):
    """Gymnasium env wrapping the arena simulation for RL training."""

    metadata = {"render_modes": []}

    def __init__(
        self,
        render_mode: str | None = None,
        config: TrainingConfig | None = None,
        *,
        scenario: ArenaScenario | None = None,
        task: EscapeCorner | None = None,
    ) -> None:
        super().__init__()
        if render_mode not in (None, *self.metadata["render_modes"]):
            raise ValueError(f"Unsupported render_mode: {render_mode!r}")
        self.render_mode = render_mode
        if config is None and scenario is not None:
            config = TrainingConfig(
                max_opponents=len(scenario.opponents),
                opponent_difficulties=("easy",) * len(scenario.opponents),
            )
        self._config = config or TrainingConfig()
        self._scenario = scenario or self._config.scenario
        self._task = task or self._config.task
        self._tick_limit = self._config.max_ticks_per_episode
        if self._task is not None:
            self._tick_limit = min(self._tick_limit, self._task.max_ticks)
        self._sim_config = self._config.resolved_simulation()
        self._arena = self._sim_config.arena
        self._obs_builder = ObservationBuilder(
            max_opponents=self._config.max_opponents,
            max_projectiles=self._config.max_projectiles,
            arena_width=self._arena.width,
            arena_height=self._arena.height,
            max_ticks_per_episode=self._tick_limit,
            max_projectile_speed=self._sim_config.combat.projectile_speed,
        )
        self._bot_strategies = _build_bot_strategies(
            self._config.opponent_difficulties,
            obs_builder=self._obs_builder,
            opponent_model_path=self._config.opponent_model_path,
        )
        self.observation_space = spaces.Box(
            low=-1.0,
            high=1.0,
            shape=(self._obs_builder.obs_dim,),
            dtype=np.float32,
        )
        self.action_space = spaces.Discrete(N_ACTIONS)

        self._state: GameState | None = None
        self._simulation: GameSimulation | None = None
        self._step_count = 0
        self._prev_agent_score = 0

    def reset(
        self,
        *,
        seed: int | None = None,
        options: dict[str, Any] | None = None,
    ) -> tuple[np.ndarray, dict[str, Any]]:
        super().reset(seed=seed)
        self._state = GameState()
        self._simulation = GameSimulation(
            self._state,
            self._sim_config,
            max_players=1 + self._config.max_opponents,
            bot_strategies=self._bot_strategies,
        )
        spawn_x, spawn_y = self._simulation.spawn_strategy.spawn(0)
        agent = Player(RL_AGENT_ID, spawn_x, spawn_y)
        self._state.players[RL_AGENT_ID] = agent
        self._simulation.prepare_round()

        scenario = (options or {}).get("scenario", self._scenario)
        if scenario is not None:
            layout = ArenaScenario.model_validate(scenario)
            bots = [player for player in self._state.players.values() if player.is_bot]
            layout.apply(agent, bots, self._arena)
        if self._task is not None:
            self._task.validate_start(agent, self._arena)

        self._step_count = 0
        self._prev_agent_score = agent.score

        obs = self._build_observation()
        return obs, self._build_info()

    def step(self, action: int) -> tuple[np.ndarray, float, bool, bool, dict[str, Any]]:
        if self._state is None:
            raise RuntimeError("step() called before reset()")
        assert self._simulation is not None
        agent = self._state.players[RL_AGENT_ID]
        if self._task is not None:
            previous_position = (agent.x, agent.y)

        result = self._simulation.step({RL_AGENT_ID: action_to_control(int(action))})
        self._step_count += 1
        terminated = result.round_finished or self._state.phase != RoundPhase.ACTIVE
        truncated = self._step_count >= self._tick_limit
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

    def snapshot(self) -> ArenaSnapshot:
        """Capture the current frame on demand, including the last tick before reset."""
        state = self._state
        if state is None:
            raise RuntimeError("Call reset() before taking a snapshot")

        return ArenaSnapshot(
            tick=state.tick,
            elapsed_seconds=state.clock.elapsed_seconds,
            phase=state.phase,
            players=tuple(
                player.snapshot(is_you=player.player_id == RL_AGENT_ID)
                for player in state.players.values()
            ),
            projectiles=tuple(
                projectile.snapshot() for projectile in state.projectiles
            ),
        )

    def render(self) -> None:
        return None

    def close(self) -> None:
        self._state = None
        self._simulation = None

    def _build_observation(self) -> np.ndarray:
        assert self._state is not None
        agent = self._state.players.get(RL_AGENT_ID)
        if agent is None:
            return np.zeros(self._obs_builder.obs_dim, dtype=np.float32)

        opponents = [
            (p.x, p.y, p.gun_angle)
            for pid, p in self._state.players.items()
            if pid != RL_AGENT_ID
        ]
        projectiles = [(p.x, p.y, p.vx, p.vy) for p in self._state.projectiles]
        return self._obs_builder.build(
            own_x=agent.x,
            own_y=agent.y,
            own_gun_angle=agent.gun_angle,
            opponents=opponents,
            projectiles=projectiles,
            tick=self._state.tick,
            phase=self._state.phase,
        )

    def _build_info(self) -> dict[str, Any]:
        assert self._state is not None
        agent = self._state.players.get(RL_AGENT_ID)
        return {
            "tick": self._state.tick,
            "phase": str(self._state.phase),
            "agent_score": agent.score if agent is not None else None,
            "step_count": self._step_count,
        }

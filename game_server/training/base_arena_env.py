"""Shared episode lifecycle, simulation tick, observations and replay snapshots."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any

import gymnasium as gym
import numpy as np
from gymnasium import spaces

from app.game_objects.player import Player
from app.protocol import PlayerSnapshot, ProjectileSnapshot
from app.room.actions import PlayerAction
from app.room.bot_models import BotControlStrategy
from app.room.round_phase import RoundPhase
from app.room.simulation import GameSimulation
from app.room.state import GameState
from training.action_mapping import N_ACTIONS
from training.config import TrainingConfig
from training.observation import ObservationBuilder
from training.scenario import ArenaScenario

RL_AGENT_ID = "rl-agent"


@dataclass(frozen=True, slots=True)
class ArenaSnapshot:
    """One visual frame, detached from the simulation and its clock."""

    tick: int
    elapsed_seconds: float
    phase: RoundPhase
    players: tuple[PlayerSnapshot, ...]
    projectiles: tuple[ProjectileSnapshot, ...]


class BaseArenaEnv(gym.Env, ABC):
    metadata = {"render_modes": []}

    def __init__(
        self, config: TrainingConfig, *, render_mode: str | None = None
    ) -> None:
        super().__init__()
        if render_mode not in (None, *self.metadata["render_modes"]):
            raise ValueError(f"Unsupported render_mode: {render_mode!r}")
        self.render_mode = render_mode
        self._config = config
        self._tick_limit = config.max_ticks_per_episode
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
        self._bot_strategies: list[BotControlStrategy] = []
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

    @property
    def config(self) -> TrainingConfig:
        """Settings actually used for this environment and its recording manifest."""
        return self._config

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
        spawn_x, spawn_y = self._agent_spawn(self._simulation)
        agent = Player(RL_AGENT_ID, spawn_x, spawn_y)
        self._state.players[RL_AGENT_ID] = agent
        self._simulation.prepare_round()

        scenario = (options or {}).get("scenario", self._config.scenario)
        if scenario is not None:
            layout = ArenaScenario.model_validate(scenario)
            bots = [player for player in self._state.players.values() if player.is_bot]
            layout.apply(agent, bots, self._arena)

        self._step_count = 0
        self._setup_episode(agent)
        return self._build_observation(), self._build_info()

    def _agent_spawn(self, simulation: GameSimulation) -> tuple[float, float]:
        return simulation.spawn_strategy.spawn(0)

    @abstractmethod
    def _setup_episode(self, agent: Player) -> None: ...

    @abstractmethod
    def step(
        self, action: int
    ) -> tuple[np.ndarray, float, bool, bool, dict[str, Any]]: ...

    @property
    def _agent(self) -> Player:
        if self._state is None:
            raise RuntimeError("step() called before reset()")
        return self._state.players[RL_AGENT_ID]

    def _advance(self, control: PlayerAction) -> tuple[bool, bool]:
        """Run one shared game tick and report round completion and the step cap."""
        assert self._simulation is not None and self._state is not None
        result = self._simulation.step({RL_AGENT_ID: control})
        self._step_count += 1
        terminated = result.round_finished or self._state.phase != RoundPhase.ACTIVE
        truncated = self._step_count >= self._tick_limit
        return terminated, truncated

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

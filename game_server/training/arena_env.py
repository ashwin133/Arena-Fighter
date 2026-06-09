"""ArenaEnv — Gymnasium environment wrapping the arena simulation.

step() runs one synchronous game tick (mirrors RoomTicker._tick() without
asyncio). Episode terminates when the round transitions out of ACTIVE
(round timer expires) and truncates at max_ticks_per_episode.

The RL agent is a Player (is_bot=False) so RoundSystem.maybe_start_round
will lift the room into the ACTIVE phase. Bots are created from the
HeuristicBotStrategy profiles specified by TrainingConfig.opponent_difficulties.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import gymnasium as gym
import numpy as np
from gymnasium import spaces

from app.game_objects.player import Player
from app.room.arena import Arena
from app.room.bot_models import BOT_PROFILES, BotControlStrategy
from app.room.bot_strategies import HeuristicBotStrategy
from app.room.bot_system import BotSystem
from app.room.config import CombatConfig, MovementConfig, RoundConfig
from app.room.player_system import PlayerSystem
from app.room.projectile_system import ProjectileSystem
from app.room.round_phase import RoundPhase
from app.room.round_system import RoundSystem
from app.room.score_system import ScoreSystem
from app.room.spawn_strategy import SpawnStrategy
from app.room.state import RoomState
from training.action_mapping import N_ACTIONS, action_to_control
from training.config import TrainingConfig
from training.observation import ObservationBuilder
from training.projectile_threat import analyze_projectile_threat
from training.rewards import RewardBreakdown, compute_reward_breakdown
from training.rl_strategy import RLBotStrategy
from training.scenarios import (
    DODGE_STATIC_SHOOTER_SCENARIO,
    SELF_PLAY_SCENARIO,
    ScenarioId,
    StaticShooterStrategy,
    is_dodge_only_scenario,
)

ARENA_ENV_ID = "ArenaFighter-v0"
RL_AGENT_ID = "rl-agent"


def _default_movement_config() -> MovementConfig:
    return MovementConfig(player_speed=1000.0, air_resistance=0.4)


def _default_combat_config() -> CombatConfig:
    import math

    return CombatConfig(
        gun_rotation_speed_rad_per_sec=math.pi / 5,
        fire_cooldown_seconds=0.625,
        projectile_speed=800.0,
        projectile_radius=4.0,
        projectile_lifetime_seconds=5.0,
        player_radius=30.0,
        gun_barrel_length=60.0,
    )


def _build_bot_strategies(
    difficulties: tuple[str, ...],
    *,
    obs_builder: ObservationBuilder,
    opponent_model_path: str | None,
    scenario: ScenarioId,
) -> list[BotControlStrategy]:
    if scenario == DODGE_STATIC_SHOOTER_SCENARIO:
        return [StaticShooterStrategy() for _ in difficulties]

    if scenario == SELF_PLAY_SCENARIO and opponent_model_path is None:
        raise ValueError("self_play scenario requires opponent_model_path")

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
    ) -> None:
        super().__init__()
        if render_mode not in (None, *self.metadata["render_modes"]):
            raise ValueError(f"Unsupported render_mode: {render_mode!r}")
        self.render_mode = render_mode
        self._config = config or TrainingConfig()
        self._movement = _default_movement_config()
        self._combat = _default_combat_config()
        self._round_config = RoundConfig(
            round_length_seconds=self._config.round_length_seconds,
        )
        self._arena = Arena(
            width=self._config.arena_width,
            height=self._config.arena_height,
        )
        self._spawn_strategy = SpawnStrategy(self._arena)
        self._obs_builder = ObservationBuilder(
            max_opponents=self._config.max_opponents,
            max_projectiles=self._config.max_projectiles,
            arena_width=self._config.arena_width,
            arena_height=self._config.arena_height,
            max_ticks_per_episode=self._config.max_ticks_per_episode,
            max_projectile_speed=self._combat.projectile_speed,
            max_player_speed=(
                self._movement.player_speed / self._movement.air_resistance
            ),
        )
        self._bot_strategies = _build_bot_strategies(
            self._config.opponent_difficulties,
            obs_builder=self._obs_builder,
            opponent_model_path=self._config.opponent_model_path,
            scenario=self._config.scenario,
        )
        self.observation_space = spaces.Box(
            low=-1.0,
            high=1.0,
            shape=(self._obs_builder.obs_dim,),
            dtype=np.float32,
        )
        self.action_space = spaces.Discrete(N_ACTIONS)

        self._state: RoomState | None = None
        self._systems_initialized = False
        self._player_system: PlayerSystem | None = None
        self._projectile_system: ProjectileSystem | None = None
        self._bot_system: BotSystem | None = None
        self._round_system: RoundSystem | None = None
        self._score_system: ScoreSystem | None = None
        self._step_count = 0
        self._prev_agent_score = 0
        self._last_reward_breakdown = RewardBreakdown(
            policy=self._config.reward_policy,
            score_reward=0.0,
            boundary_penalty=0.0,
        )

    def reset(
        self,
        *,
        seed: int | None = None,
        options: dict[str, Any] | None = None,
    ) -> tuple[np.ndarray, dict[str, Any]]:
        super().reset(seed=seed)
        self._state = RoomState(
            run_id="training",
            max_players=1 + self._config.max_opponents,
        )
        self._score_system = ScoreSystem()
        self._player_system = PlayerSystem(self._arena, self._movement, self._combat)
        self._projectile_system = ProjectileSystem(
            self._arena,
            self._combat,
            self._state.clock,
            self._state.projectile_ids,
            self._score_system,
        )
        self._bot_system = BotSystem(
            spawn_strategy=self._spawn_strategy,
            strategies=self._bot_strategies,
        )
        self._round_system = RoundSystem(
            self._round_config,
            self._state.clock,
            self._spawn_strategy,
            self._state.projectile_ids,
        )

        spawn_x, spawn_y = self._spawn_strategy.spawn(0)
        agent = Player(RL_AGENT_ID, spawn_x, spawn_y)
        self._state.players[RL_AGENT_ID] = agent

        # sync_bots fills up to len(self._bot_strategies) bot slots
        self._bot_system.sync_bots(self._state)
        # maybe_start_round transitions WAITING -> ACTIVE (agent is non-bot)
        self._round_system.maybe_start_round(self._state)

        self._step_count = 0
        self._prev_agent_score = agent.score

        obs = self._build_observation()
        return obs, self._build_info()

    def step(self, action: int) -> tuple[np.ndarray, float, bool, bool, dict[str, Any]]:
        if self._state is None:
            raise RuntimeError("step() called before reset()")
        assert self._player_system is not None
        assert self._projectile_system is not None
        assert self._bot_system is not None
        assert self._round_system is not None

        dt = self._config.dt
        agent = self._state.players.get(RL_AGENT_ID)
        threat_risk_before = (
            self._compute_agent_projectile_risk(agent) if agent is not None else 0.0
        )
        self._state.clock.advance_elapsed(dt)
        self._bot_system.sync_bots(self._state)
        self._state.reset_if_empty()
        self._round_system.maybe_start_round(self._state)

        bot_controls = self._bot_system.compute_bot_controls(self._state)
        for bot_id, ctrl in bot_controls.items():
            bot = self._state.players.get(bot_id)
            if bot is not None:
                bot.accel_x = ctrl.move_x
                bot.accel_y = ctrl.move_y
                bot.fire_pressed = ctrl.fire

        if agent is not None:
            control = action_to_control(int(action))
            agent.accel_x = control.move_x
            agent.accel_y = control.move_y
            agent.fire_pressed = (
                control.fire and not is_dodge_only_scenario(self._config.scenario)
            )

        if self._state.phase == RoundPhase.ACTIVE:
            self._state.clock.advance_round(dt)
            self._player_system.step_players(self._state.players.values(), dt)
            self._projectile_system.update(self._state, dt)
            self._state.tick += 1

        round_batch = self._round_system.step(self._state, dt)

        curr_score = agent.score if agent is not None else self._prev_agent_score
        threat_risk_after = (
            self._compute_agent_projectile_risk(agent) if agent is not None else 0.0
        )
        reward_breakdown = (
            compute_reward_breakdown(
                policy=self._config.reward_policy,
                prev_score=self._prev_agent_score,
                curr_score=curr_score,
                x=agent.x,
                y=agent.y,
                arena_width=self._config.arena_width,
                arena_height=self._config.arena_height,
                boundary_zone_fraction=self._config.boundary_zone_fraction,
                boundary_penalty_scale=self._config.boundary_penalty_scale,
                threat_risk_before=threat_risk_before,
                threat_risk_after=threat_risk_after,
                threat_penalty_scale=self._config.threat_penalty_scale,
                potential_shaping_scale=self._config.potential_shaping_scale,
                potential_gamma=self._config.potential_gamma,
            )
            if agent is not None
            else RewardBreakdown(
                policy=self._config.reward_policy,
                score_reward=0.0,
                boundary_penalty=0.0,
            )
        )
        reward = reward_breakdown.total
        self._last_reward_breakdown = reward_breakdown
        self._prev_agent_score = curr_score

        self._step_count += 1
        terminated = round_batch is not None or self._state.phase != RoundPhase.ACTIVE
        truncated = self._step_count >= self._config.max_ticks_per_episode

        obs = self._build_observation()
        return obs, reward, terminated, truncated, self._build_info()

    def render(self) -> None:
        return None

    def close(self) -> None:
        self._state = None
        self._player_system = None
        self._projectile_system = None
        self._bot_system = None
        self._round_system = None
        self._score_system = None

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
            own_vel_x=agent.vel_x,
            own_vel_y=agent.vel_y,
            opponents=opponents,
            projectiles=projectiles,
            tick=self._state.tick,
            phase=self._state.phase,
        )

    def _compute_agent_projectile_risk(self, agent: Player) -> float:
        assert self._state is not None
        hit_radius = self._combat.player_radius + self._combat.projectile_radius
        risk = 0.0
        for projectile in self._state.projectiles:
            if projectile.owner_id == agent.player_id:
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
                hit_radius=hit_radius,
                horizon_seconds=self._config.threat_horizon_seconds,
            )
            risk += threat.risk
        return risk

    def _build_info(self) -> dict[str, Any]:
        assert self._state is not None
        agent = self._state.players.get(RL_AGENT_ID)
        return {
            "tick": self._state.tick,
            "phase": str(self._state.phase),
            "agent_score": agent.score if agent is not None else None,
            "step_count": self._step_count,
            "reward": self._last_reward_breakdown.to_info(),
        }

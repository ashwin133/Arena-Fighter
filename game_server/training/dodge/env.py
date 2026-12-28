"""Movement-only drills with independent projectile and reward settings."""

import math
from collections.abc import Callable, Sequence
from copy import deepcopy
from dataclasses import asdict
from typing import Any

import numpy as np

from app.game_objects.player import Player
from app.room.actions import PlayerAction
from app.room.config import SimulationConfig
from app.room.simulation import GameSimulation
from training.action_mapping import action_to_control
from training.base_arena_env import BaseArenaEnv
from training.config import DodgeConfig, TrainingConfig

from .guidance import HomingGuidance, ProjectileGuidance, StraightGuidance
from .rewards import DangerPenalty, RewardFunction, SurvivalReward, Tick
from .spawning import PeriodicSpawner, ProjectileSpawner, launch


def _dodge_config(settings: DodgeConfig, max_opponents: int) -> TrainingConfig:
    """Reserve observation slots for later combat training without spawning bots."""
    simulation = SimulationConfig()
    combat = simulation.combat
    arena = simulation.arena
    min_distance = combat.player_radius + combat.projectile_radius
    max_distance = min(arena.width, arena.height) / 2 - combat.projectile_radius
    if not min_distance < settings.spawn_distance <= max_distance:
        raise ValueError(
            f"spawn_distance must be > {min_distance} and <= {max_distance}"
        )
    if settings.spawn_interval is not None and settings.spawn_interval < simulation.dt:
        raise ValueError("spawn_interval must be at least one simulation tick")
    combat = combat.model_copy(update={"projectile_speed": settings.projectile_speed})
    return TrainingConfig(
        simulation=simulation.model_copy(update={"combat": combat}),
        opponent_difficulties=(),
        max_opponents=max_opponents,
        max_ticks_per_episode=math.ceil(settings.duration_seconds * simulation.tick_hz),
        round_length_seconds=settings.duration_seconds,
        dodge=settings,
    )


class DodgeEnv(BaseArenaEnv):
    def __init__(
        self,
        *,
        spawner: ProjectileSpawner | None = None,
        guidance: ProjectileGuidance = StraightGuidance(),
        rewards: Sequence[RewardFunction] = (SurvivalReward(),),
        random_start: bool = False,
        action_repeat: int = 1,
        gamma: float = 0.99,
        duration_seconds: float = 10,
        max_opponents: int = 1,
        render_mode: str | None = None,
        spawn_interval: float | None = None,
        spawn_distance: float | None = None,
        projectile_speed: float | None = None,
        aim_std_degrees: float | None = None,
    ) -> None:
        # Preserve the original straight drill's constructor and Gym options.
        if spawner is None:
            spawner = PeriodicSpawner(
                interval=0.5 if spawn_interval is None else spawn_interval,
                distance=600 if spawn_distance is None else spawn_distance,
                speed=800 if projectile_speed is None else projectile_speed,
                aim_std_degrees=10 if aim_std_degrees is None else aim_std_degrees,
            )
        elif any(
            value is not None
            for value in (
                spawn_interval,
                spawn_distance,
                projectile_speed,
                aim_std_degrees,
            )
        ):
            raise ValueError("Set launch options on the supplied spawner")
        if len({r.name for r in rewards}) != len(rewards):
            raise ValueError("Each reward must have a unique name")
        self.spawner = spawner
        self.guidance = guidance
        self.rewards = deepcopy(tuple(rewards))
        self.settings = DodgeConfig(
            spawn_interval=spawner.interval,
            spawn_distance=spawner.distance,
            projectile_speed=spawner.speed,
            aim_std_degrees=spawner.aim_std_degrees,
            lifetime=spawner.lifetime,
            ricochet=spawner.ricochet,
            freeze_ticks=spawner.freeze_ticks,
            homing=isinstance(guidance, HomingGuidance),
            max_turn_rate=guidance.max_turn_rate,
            rewards={r.name: asdict(r) for r in rewards},
            random_start=random_start,
            action_repeat=action_repeat,
            gamma=gamma,
            duration_seconds=duration_seconds,
        )
        super().__init__(
            _dodge_config(self.settings, max_opponents), render_mode=render_mode
        )
        self.on_tick: Callable[[int, float, bool, bool], None] | None = None

    def _agent_spawn(self, simulation: GameSimulation) -> tuple[float, float]:
        if not self.settings.random_start:
            return super()._agent_spawn(simulation)
        radius = self._sim_config.combat.player_radius
        return (
            self.np_random.uniform(radius, self._arena.width - radius),
            self.np_random.uniform(radius, self._arena.height - radius),
        )

    def _spawn_if_due(self, agent: Player) -> None:
        assert self._state is not None
        if self.spawner.due(self._step_count, self._sim_config.tick_hz):
            shot = launch(
                self.spawner,
                agent,
                self._state.projectile_ids.next_id(),
                self._sim_config,
                self.np_random,
            )
            self._state.projectiles.append(shot)

    def _setup_episode(self, agent: Player) -> None:
        assert self._state is not None
        self._spawn_if_due(agent)
        for reward in self.rewards:
            if isinstance(reward, DangerPenalty):
                reward.reset(
                    Tick(
                        agent,
                        self._state.projectiles,
                        self._sim_config,
                        None,
                        self.settings.gamma,
                    )
                )

    def _tick(self, movement: PlayerAction) -> Tick:
        agent = self._agent
        assert self._state is not None
        for shot in self._state.projectiles:
            self.guidance.steer(shot, agent, self.config.dt)
        finished, limit = self._advance(movement)
        outcome = None
        if agent.hit_count:
            outcome = "hit"
        elif finished or limit:
            outcome = "survived"
        else:
            self._spawn_if_due(agent)
        return Tick(
            agent,
            self._state.projectiles,
            self._sim_config,
            outcome,
            self.settings.gamma,
        )

    def step(self, action: int) -> tuple[np.ndarray, float, bool, bool, dict[str, Any]]:
        control = action_to_control(int(action))
        movement = PlayerAction(control.move_x, control.move_y)
        components = {reward.name: 0.0 for reward in self.rewards}
        for index in range(self.settings.action_repeat):
            tick = self._tick(movement)
            tick_reward = 0.0
            for reward in self.rewards:
                value = reward(tick)
                tick_reward += value
                components[reward.name] += self.settings.gamma**index * value
            done = tick.outcome is not None
            if self.on_tick:
                self.on_tick(action, tick_reward, done, False)
            if done:
                break
        info = self._build_info()
        info.update(ticks_elapsed=index + 1, reward_components=components)
        if done:
            info["task_outcome"] = tick.outcome
        return self._build_observation(), sum(components.values()), done, False, info

"""Survive periodic shots aimed at the learner's position at launch."""

import math
from typing import Any

import numpy as np

from app.game_objects.player import Player
from app.game_objects.projectile import Projectile
from app.room.actions import PlayerAction
from app.room.config import SimulationConfig
from training.action_mapping import action_to_control
from training.base_arena_env import BaseArenaEnv
from training.config import DodgeConfig, TrainingConfig

SURVIVAL_REWARD = 0.01
COMPLETION_BONUS = 1.0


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
    if settings.spawn_interval < simulation.dt:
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
        spawn_interval: float = 0.5,
        spawn_distance: float = 600,
        projectile_speed: float = 800,
        aim_std_degrees: float = 10,
        duration_seconds: float = 10,
        max_opponents: int = 1,
        render_mode: str | None = None,
    ) -> None:
        self.settings = DodgeConfig(
            spawn_interval=spawn_interval,
            spawn_distance=spawn_distance,
            projectile_speed=projectile_speed,
            aim_std_degrees=aim_std_degrees,
            duration_seconds=duration_seconds,
        )
        super().__init__(
            _dodge_config(self.settings, max_opponents), render_mode=render_mode
        )
        self._interval_ticks = round(
            self.settings.spawn_interval * self._sim_config.tick_hz
        )

    def _setup_episode(self, agent: Player) -> None:
        self._launch(agent)

    def step(self, action: int) -> tuple[np.ndarray, float, bool, bool, dict[str, Any]]:
        agent = self._agent
        # Keep the combat action space for checkpoint transfer. Only movement applies.
        control = action_to_control(int(action))
        round_finished, limit = self._advance(
            PlayerAction(control.move_x, control.move_y)
        )
        info = self._build_info()
        reward = SURVIVAL_REWARD
        if agent.hit_count:
            reward = -1.0
            info["task_outcome"] = "hit"
        elif round_finished or limit:
            reward += COMPLETION_BONUS
            info["task_outcome"] = "survived"
        elif self._step_count % self._interval_ticks == 0:
            self._launch(agent)

        # The fixed survival horizon is the objective, not an external interruption.
        terminated = bool(agent.hit_count or round_finished or limit)
        return self._build_observation(), reward, terminated, False, info

    def _spawn_position(self, agent: Player) -> tuple[float, float]:
        radius = self._sim_config.combat.projectile_radius
        distance = self.settings.spawn_distance
        for _ in range(64):
            angle = self.np_random.uniform(0, math.tau)
            x = agent.x + distance * math.cos(angle)
            y = agent.y + distance * math.sin(angle)
            if (
                radius <= x <= self._arena.width - radius
                and radius <= y <= self._arena.height - radius
            ):
                return x, y

        # The validated radius always fits along the inward diagonal, even in a corner.
        offset = distance / math.sqrt(2)
        return (
            agent.x + math.copysign(offset, self._arena.width / 2 - agent.x),
            agent.y + math.copysign(offset, self._arena.height / 2 - agent.y),
        )

    def _launch(self, agent: Player) -> None:
        assert self._state is not None
        x, y = self._spawn_position(agent)
        target = math.atan2(agent.y - y, agent.x - x)
        angle = target + self.np_random.normal(
            0, math.radians(self.settings.aim_std_degrees)
        )
        combat = self._sim_config.combat
        self._state.projectiles.append(
            Projectile(
                projectile_id=self._state.projectile_ids.next_id(),
                owner_id="environment",
                x=x,
                y=y,
                vx=combat.projectile_speed * math.cos(angle),
                vy=combat.projectile_speed * math.sin(angle),
                lifetime_seconds=combat.projectile_lifetime_seconds,
                spawn_freeze_ticks=combat.projectile_spawn_freeze_ticks,
            )
        )

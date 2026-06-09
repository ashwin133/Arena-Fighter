"""Tests for RLBotStrategy.

We train a tiny REINFORCE model on the env, save it, then reload via
RLBotStrategy and confirm decide() produces a valid BotControlOutput for
a BotWorldView. Uses /tmp for the checkpoint to avoid polluting ./models.
"""

from __future__ import annotations

import tempfile
from pathlib import Path

import gymnasium as gym
import numpy as np
import pytest

import training  # registers env
from app.room.bot_models import BotPlayerView, BotProjectileView, BotWorldView
from app.room.round_phase import RoundPhase
from training.config import TrainingConfig
from training.observation import ObservationBuilder
from training.rl_strategy import RLBotStrategy


def _train_tiny_model(model_path: Path) -> None:
    pytest.importorskip("rl_sandbox")
    from rl_sandbox.envs.registry import EnvSpec
    from rl_sandbox.models.training import TrainingConfig as AlgoConfig
    from rl_sandbox.training.reinforce import ReinforceTrainer

    arena_config = TrainingConfig(
        max_opponents=1,
        opponent_difficulties=("easy",),
        round_length_seconds=0.5,
        max_ticks_per_episode=30,
    )
    env = gym.make(training.ARENA_ENV_ID, config=arena_config)
    spec = EnvSpec(
        env_id=training.ARENA_ENV_ID,
        physics_tick_s=arena_config.dt,
        solved_reward_threshold=10.0,
        default_max_steps=arena_config.max_ticks_per_episode,
    )
    algo_config = AlgoConfig(
        num_episodes=2, gamma=0.99, learning_rate=1e-3, hidden_size=32
    )
    trainer = ReinforceTrainer(env=env, config=algo_config, spec=spec)
    trainer.train()
    trainer.save_model(model_path)
    env.close()


def test_rl_strategy_loads_and_decides():
    with tempfile.TemporaryDirectory() as tmp:
        model_path = Path(tmp) / "model.pt"
        _train_tiny_model(model_path)

        obs_builder = ObservationBuilder(
            max_opponents=1,
            max_projectiles=15,
            arena_width=2000.0,
            arena_height=2000.0,
            max_ticks_per_episode=3600,
            max_projectile_speed=800.0,
            max_player_speed=2500.0,
        )
        strategy = RLBotStrategy(
            model_path=model_path,
            env_id=training.ARENA_ENV_ID,
            obs_builder=obs_builder,
        )

        view = BotWorldView(
            me=BotPlayerView(player_id="rl-agent", x=1000, y=1000, gun_angle=0.0),
            others=[BotPlayerView(player_id="bot-1", x=1100, y=1100, gun_angle=0.0)],
            tick=10,
            phase=RoundPhase.ACTIVE,
        )
        output = strategy.decide(view)

        # Movement vectors are always unit-length or zero
        magnitude = (output.move_x**2 + output.move_y**2) ** 0.5
        assert magnitude <= 1.0 + 1e-6
        assert isinstance(output.fire, bool)


def test_rl_strategy_passes_projectiles_to_observation_builder(monkeypatch):
    class FakePolicy:
        def choose_action(self, action_space, obs):
            return 0

    class RecordingObservationBuilder(ObservationBuilder):
        def __init__(self) -> None:
            super().__init__(
                max_opponents=1,
                max_projectiles=15,
                arena_width=2000.0,
                arena_height=2000.0,
                max_ticks_per_episode=3600,
                max_projectile_speed=800.0,
                max_player_speed=2500.0,
            )
            self.projectiles: list[tuple[float, float, float, float]] | None = None
            self.own_velocity: tuple[float, float] | None = None

        def build(
            self,
            *,
            own_x: float,
            own_y: float,
            own_gun_angle: float,
            own_vel_x: float = 0.0,
            own_vel_y: float = 0.0,
            opponents: list[tuple[float, float, float]],
            projectiles: list[tuple[float, float, float, float]],
            tick: int,
            phase: RoundPhase,
        ) -> np.ndarray:
            self.projectiles = projectiles
            self.own_velocity = (own_vel_x, own_vel_y)
            return np.zeros(self.obs_dim, dtype=np.float32)

    monkeypatch.setattr(
        "training.rl_strategy._load_policy", lambda model_path, env_id: FakePolicy()
    )
    obs_builder = RecordingObservationBuilder()
    strategy = RLBotStrategy(
        model_path=Path("unused.pt"),
        env_id=training.ARENA_ENV_ID,
        obs_builder=obs_builder,
    )
    view = BotWorldView(
        me=BotPlayerView(
            player_id="rl-agent",
            x=1000,
            y=1000,
            vel_x=11.0,
            vel_y=-12.0,
            gun_angle=0.0,
        ),
        others=[BotPlayerView(player_id="bot-1", x=1100, y=1100, gun_angle=0.0)],
        projectiles=[
            BotProjectileView(
                projectile_id="projectile-1",
                owner_id="bot-1",
                x=50.0,
                y=60.0,
                vx=7.0,
                vy=-8.0,
            )
        ],
        tick=10,
        phase=RoundPhase.ACTIVE,
    )

    strategy.decide(view)

    assert obs_builder.projectiles == [(50.0, 60.0, 7.0, -8.0)]
    assert obs_builder.own_velocity == (11.0, -12.0)

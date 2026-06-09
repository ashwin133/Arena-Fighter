import gymnasium as gym
import numpy as np
import pytest

import training  # registers the env
from app.game_objects.projectile import Projectile
from app.room.bot_models import BotControlOutput
from training.arena_env import RL_AGENT_ID, ArenaEnv
from training.config import TrainingConfig


def _short_config() -> TrainingConfig:
    # Tiny episodes: 1 second of game time at 60Hz = 60 ticks, fits round_length
    return TrainingConfig(
        max_opponents=1,
        opponent_difficulties=("easy",),
        round_length_seconds=1.0,
        max_ticks_per_episode=120,
    )


def _no_opponent_config() -> TrainingConfig:
    return TrainingConfig(
        max_opponents=0,
        opponent_difficulties=(),
        round_length_seconds=999.0,
        max_ticks_per_episode=120,
        boundary_penalty_scale=0.1,
        boundary_zone_fraction=0.25,
    )


def test_registered_env_can_be_made():
    env = gym.make(training.ARENA_ENV_ID, config=_short_config())
    try:
        obs, info = env.reset()
        shape = env.observation_space.shape
        assert shape is not None
        assert obs.shape == (shape[0],)
        assert info["agent_score"] == 0
    finally:
        env.close()


def test_observation_shape_and_action_space():
    env = ArenaEnv(config=_short_config())
    assert isinstance(env.action_space, gym.spaces.Discrete)
    assert env.action_space.n == 18
    shape = env.observation_space.shape
    assert shape is not None and len(shape) == 1
    assert env.observation_space.dtype == np.float32


def test_reset_puts_agent_and_bots_in_room():
    env = ArenaEnv(config=_short_config())
    env.reset()
    assert env._state is not None
    assert RL_AGENT_ID in env._state.players
    # One human + one bot
    assert len(env._state.players) == 2
    assert sum(1 for p in env._state.players.values() if p.is_bot) == 1


def test_reset_starts_round_in_active_phase():
    env = ArenaEnv(config=_short_config())
    _, info = env.reset()
    assert info["phase"] == "active"


def test_step_advances_tick():
    env = ArenaEnv(config=_short_config())
    env.reset()
    assert env._state is not None
    initial_tick = env._state.tick
    env.step(0)
    assert env._state.tick == initial_tick + 1


def test_step_returns_5_tuple_with_correct_types():
    env = ArenaEnv(config=_short_config())
    env.reset()
    obs, reward, terminated, truncated, info = env.step(0)
    assert isinstance(obs, np.ndarray)
    assert isinstance(reward, float)
    assert isinstance(terminated, bool)
    assert isinstance(truncated, bool)
    assert isinstance(info, dict)
    assert info["reward"]["policy"] == "score_boundary"
    assert "score_reward" in info["reward"]
    assert "boundary_penalty" in info["reward"]
    assert "total" in info["reward"]


def test_episode_terminates_when_round_ends():
    # Very short round, plenty of ticks to reach it
    config = TrainingConfig(
        max_opponents=1,
        opponent_difficulties=("easy",),
        round_length_seconds=0.5,
        max_ticks_per_episode=1000,
    )
    env = ArenaEnv(config=config)
    env.reset()
    terminated = False
    for _ in range(200):
        _, _, terminated, _, _ = env.step(0)
        if terminated:
            break
    assert terminated


def test_episode_truncates_at_max_ticks():
    # Long round, low max_ticks
    config = TrainingConfig(
        max_opponents=1,
        opponent_difficulties=("easy",),
        round_length_seconds=999.0,
        max_ticks_per_episode=5,
    )
    env = ArenaEnv(config=config)
    env.reset()
    truncated = False
    for _ in range(10):
        _, _, terminated, truncated, _ = env.step(0)
        if terminated or truncated:
            break
    assert truncated


def test_step_before_reset_raises():
    env = ArenaEnv(config=_short_config())
    with pytest.raises(RuntimeError):
        env.step(0)


def test_unknown_difficulty_raises():
    config = TrainingConfig(opponent_difficulties=("god-tier",))
    with pytest.raises(ValueError):
        ArenaEnv(config=config)


def test_opponent_model_path_uses_rl_bot_strategy(monkeypatch):
    created: list[tuple[str, str]] = []

    class FakeRLBotStrategy:
        def __init__(self, model_path, env_id, obs_builder) -> None:
            created.append((str(model_path), env_id))

        def decide(self, view) -> BotControlOutput:
            return BotControlOutput(move_x=0.0, move_y=0.0, fire=False)

    monkeypatch.setattr("training.arena_env.RLBotStrategy", FakeRLBotStrategy)
    config = TrainingConfig(
        max_opponents=1,
        opponent_difficulties=("easy",),
        opponent_model_path="./models/current.pt",
    )

    env = ArenaEnv(config=config)
    env.reset()
    env.step(0)

    assert created == [("models/current.pt", "ArenaFighter-v0")]


def test_invalid_render_mode_raises():
    with pytest.raises(ValueError):
        ArenaEnv(render_mode="human")


def test_reset_clears_state_between_episodes():
    env = ArenaEnv(config=_short_config())
    env.reset()
    for _ in range(20):
        env.step(0)
    obs2, info2 = env.reset()
    assert env._state is not None
    assert env._state.tick == 0
    assert info2["agent_score"] == 0


def test_step_penalizes_agent_at_boundary_without_score_change():
    env = ArenaEnv(config=_no_opponent_config())
    env.reset()
    assert env._state is not None
    agent = env._state.players[RL_AGENT_ID]
    agent.x = 1000.0
    agent.y = 0.0

    _, reward, _, _, _ = env.step(0)

    assert reward < 0.0


def test_step_does_not_penalize_agent_at_center_without_score_change():
    env = ArenaEnv(config=_no_opponent_config())
    env.reset()
    assert env._state is not None
    agent = env._state.players[RL_AGENT_ID]
    agent.x = 1000.0
    agent.y = 1000.0

    _, reward, _, _, _ = env.step(0)

    assert reward == 0.0


def test_threat_reward_policy_penalizes_incoming_projectile():
    env = ArenaEnv(
        config=TrainingConfig(
            max_opponents=0,
            opponent_difficulties=(),
            round_length_seconds=999.0,
            max_ticks_per_episode=120,
            boundary_penalty_scale=0.0,
            reward_policy="score_boundary_threat",
            threat_penalty_scale=1.0,
            threat_horizon_seconds=2.0,
        )
    )
    env.reset()
    assert env._state is not None
    agent = env._state.players[RL_AGENT_ID]
    agent.x = 1000.0
    agent.y = 1000.0
    env._state.projectiles.append(
        Projectile(
            "projectile-1",
            owner_id="bot-1",
            x=1100.0,
            y=1000.0,
            vx=-100.0,
            vy=0.0,
        )
    )

    _, reward, _, _, info = env.step(0)

    assert reward < 0.0
    assert info["reward"]["threat_penalty"] < 0.0
    assert info["reward"]["threat_risk_after"] > 0.0

"""On-demand viewer snapshots of the headless arena."""

from unittest.mock import patch

import gymnasium as gym
import pytest

from app.game_objects.player import Player
from app.game_objects.projectile import Projectile
from app.room.round_phase import RoundPhase
from training import ARENA_ENV_ID
from training.arena_env import RL_AGENT_ID, ArenaEnv
from training.config import TrainingConfig


def test_snapshot_requires_an_open_episode() -> None:
    env = ArenaEnv()
    with pytest.raises(RuntimeError, match="reset"):
        env.snapshot()
    env.reset()
    env.close()
    with pytest.raises(RuntimeError, match="reset"):
        env.snapshot()


def test_gym_wrapper_can_read_the_initial_frame_without_advancing_time() -> None:
    with gym.make(ARENA_ENV_ID, config=TrainingConfig(max_opponents=1)) as env:
        env.reset()
        snapshot = env.get_wrapper_attr("snapshot")
        initial = snapshot()
        assert initial.tick == 0
        assert initial.elapsed_seconds == 0
        assert initial.phase == RoundPhase.ACTIVE
        assert initial.projectiles == ()
        assert len(initial.players) == 2
        assert [p.id for p in initial.players if p.is_you] == [RL_AGENT_ID]
        assert snapshot() == initial


def test_snapshot_preserves_movement_and_projectiles_across_reset() -> None:
    config = TrainingConfig(max_opponents=0, opponent_difficulties=())
    env = ArenaEnv(config=config)
    env.reset()
    assert env._state is not None
    env._state.projectiles.append(Projectile("shot", RL_AGENT_ID, 100, 200, 60, 0))
    initial = env.snapshot()
    start_x = initial.players[0].x

    env.step(3)  # Move east.
    moved = env.snapshot()
    assert moved.tick == 1
    assert moved.elapsed_seconds == pytest.approx(config.dt)
    assert moved.players[0].x > start_x
    shot = moved.projectiles[0]
    assert shot.id == "shot"
    assert shot.owner_id == RL_AGENT_ID
    assert shot.x == pytest.approx(100 + 60 * config.dt)
    assert shot.vx == 60

    env.reset()
    assert env.snapshot().projectiles == ()
    assert initial.players[0].x == start_x
    assert initial.projectiles[0].x == 100
    assert moved.projectiles[0].x == pytest.approx(100 + 60 * config.dt)


def test_headless_steps_do_not_capture_frames() -> None:
    env = ArenaEnv(config=TrainingConfig(max_opponents=0, opponent_difficulties=()))
    with (
        patch.object(Player, "snapshot") as player_snapshot,
        patch.object(Projectile, "snapshot") as projectile_snapshot,
    ):
        env.reset()
        assert env._state is not None
        env._state.projectiles.append(Projectile("shot", RL_AGENT_ID, 100, 200, 60, 0))
        env.step(0)
    player_snapshot.assert_not_called()
    projectile_snapshot.assert_not_called()

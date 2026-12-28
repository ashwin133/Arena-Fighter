"""Play the same encounter through the live input path and the Gym adapter."""

import asyncio

from app.game_objects.projectile import Projectile
from app.game_objects.room import GameRoom
from app.protocol import InputMessage
from app.room.bot_models import BOT_PROFILES
from app.room.bot_strategies import HeuristicBotStrategy
from app.room.config import RoundConfig, SimulationConfig
from app.room.round_phase import RoundPhase
from tests.conftest import WebsocketCallable
from training.arena_env import RL_AGENT_ID, ArenaEnv
from training.config import TrainingConfig


def test_room_and_training_match_through_hit_recovery_and_round_end(
    make_websocket: WebsocketCallable,
) -> None:
    config = SimulationConfig(round=RoundConfig(round_length_seconds=4))
    room = GameRoom(
        config=config,
        snapshot_hz=10,
        bot_strategies=[HeuristicBotStrategy(BOT_PROFILES["easy"])],
    )
    env = ArenaEnv(config=TrainingConfig(simulation=config, max_opponents=1))

    async def play() -> None:
        await room.register("lobby-1", RL_AGENT_ID, make_websocket())
        env.reset()
        live = room._state
        training = env._state
        assert training is not None
        for state in (live, training):
            player = state.players[RL_AGENT_ID]
            # 40 units hits at the live radius (30 + 20), but missed at 30 + 4.
            state.projectiles.append(
                Projectile("incoming", "bot-1", player.x, player.y + 40, 0, 0)
            )

        # A held keyboard action must agree with repeated east + fire (action 12).
        await room.update_input(
            RL_AGENT_ID,
            InputMessage(type="input", seq=1, move={"x": 1, "y": 0}, fire=True),
        )
        saw_spawn = False
        for tick in range(1, 250):
            await room._ticker._tick(config.dt)
            _, _, terminated, truncated, _ = env.step(12)
            assert not truncated
            assert live.tick == training.tick == tick
            assert live.phase == training.phase
            frame = env.snapshot()
            assert frame.tick == live.tick
            assert frame.phase == live.phase
            assert frame.elapsed_seconds == live.clock.elapsed_seconds
            assert frame.players == tuple(
                player.snapshot(player.player_id == RL_AGENT_ID)
                for player in live.players.values()
            )
            assert frame.projectiles == tuple(
                projectile.snapshot() for projectile in live.projectiles
            )
            assert live.players.keys() == training.players.keys()
            for pid, fighter in live.players.items():
                other = training.players[pid]
                assert fighter.snapshot(False) == other.snapshot(False)
                assert (fighter.vel_x, fighter.vel_y) == (other.vel_x, other.vel_y)
            assert [vars(p) for p in live.projectiles] == [
                vars(p) for p in training.projectiles
            ]
            agent = live.players[RL_AGENT_ID]
            if tick == 1:
                assert agent.frozen and agent.score == -1
                assert live.players["bot-1"].score == 1
            if tick == 121:
                assert not agent.frozen and agent.hit_cooldown > 0
            if any(
                p.owner_id == RL_AGENT_ID and p.spawn_freeze_ticks == 3
                for p in live.projectiles
            ):
                saw_spawn = True
            if terminated:
                break

        assert saw_spawn
        assert terminated and live.phase == RoundPhase.ROUND_END
        assert live.last_round_top_players == training.last_round_top_players

    asyncio.run(play())

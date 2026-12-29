import asyncio

import numpy as np
import pytest

from app.game_objects.room import RoomFullError
from app.main import LOBBY_MAX_PLAYERS, GameServerLifespan
from app.room.action_mapping import action_to_control
from app.room.actions import PlayerAction
from app.room.bot_configs import create_lobby_bot_strategies
from app.room.bot_models import BotPlayerView, BotProjectileView, BotWorldView
from app.room.duel import DuelStrategy, observation
from app.room.round_phase import RoundPhase
from app.settings import GameServerSettings
from tests.conftest import WebsocketCallable


def view(
    x: float, tick: int = 0, phase: RoundPhase = RoundPhase.ACTIVE
) -> BotWorldView:
    return BotWorldView(
        me=BotPlayerView(player_id="bot", x=x, y=1000, gun_angle=0),
        others=[BotPlayerView(player_id="pilot", x=1000, y=1000, gun_angle=0)],
        tick=tick,
        phase=phase,
    )


def test_checkpoint_actions_and_round_reset() -> None:
    strategy = create_lobby_bot_strategies("agent-duel")[0]
    assert isinstance(strategy, DuelStrategy)
    assert create_lobby_bot_strategies("agent-duel")[0] is not strategy
    # Reference actions from the original PyTorch checkpoint.
    assert strategy.decide(view(500)) == action_to_control(10)
    for tick in range(1, 6):
        assert strategy.decide(view(1900, tick)) == action_to_control(10)
    assert strategy.decide(view(1900, 6)) == action_to_control(17)
    assert strategy.decide(view(1900, 7, RoundPhase.COUNTDOWN)) == PlayerAction()
    assert strategy.decide(view(500, 7)) == action_to_control(10)


def test_observation_uses_relative_velocity_and_nearest_shots() -> None:
    state = view(500)
    me = state.me.model_copy(update={"vel_x": 100.0})
    shots = [
        BotProjectileView(
            projectile_id=str(i),
            owner_id="pilot",
            x=500 + i * 100,
            y=1000,
            vx=-100,
            vy=0,
        )
        for i in range(11, 0, -1)
    ]
    obs = observation(state.model_copy(update={"me": me, "projectiles": shots}), 3600)
    assert obs.shape == (114,)
    assert obs[3] == pytest.approx(np.tanh(0.1))
    assert obs[10:15].sum() == 0
    # The nearest shot closes 100 units at 200 units/s, with no miss distance.
    np.testing.assert_allclose(obs[20:24], [np.tanh(-0.25), 0, 1 / 3, 0])
    np.testing.assert_allclose(obs[105:], [0.25, 0.75, 0.5, 0.5, 1, 0, 1, 0, 0])


def test_duel_keeps_one_bot_seat_even_before_first_tick(
    make_websocket: WebsocketCallable,
) -> None:
    server = GameServerLifespan(GameServerSettings())
    room = server._build_room("agent-duel", LOBBY_MAX_PLAYERS["agent-duel"])
    asyncio.run(room.register("agent-duel", "first", make_websocket()))
    with pytest.raises(RoomFullError):
        asyncio.run(room.register("agent-duel", "second", make_websocket()))
    asyncio.run(room._ticker._tick(1 / 60))
    assert room._state.players["bot-1"].is_bot
    asyncio.run(room.unregister("first"))
    asyncio.run(room.register("agent-duel", "second", make_websocket()))

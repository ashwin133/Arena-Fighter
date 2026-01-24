import asyncio

from app.game_objects.player import Player
from app.room.state import RoomState
from app.room.ticker import RoomTicker


def test_room_ticker_advances_players() -> None:
    state = RoomState()
    player = Player("player", 0.0, 0.0)
    player.apply_input(1.0, 0.0, seq=1)
    state.players[player.player_id] = player

    ticker = RoomTicker(
        state,
        tick_hz=60,
        player_speed=10.0,
        arena_size=100.0,
        air_resistance=0.0,
    )
    asyncio.run(ticker._tick(1.0))

    assert player.x == 10.0
    assert state.tick == 1

from app.room.arena import Arena
from app.room.spawn_strategy import SpawnStrategy


def test_spawn_strategy_positions() -> None:
    strategy = SpawnStrategy(Arena(width=100.0, height=100.0), spacing=10.0)
    assert strategy.spawn(0) == (50.0, 50.0)
    assert strategy.spawn(1) == (60.0, 50.0)
    assert strategy.spawn(10) == (100.0, 50.0)

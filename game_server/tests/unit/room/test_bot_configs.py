from app.room.bot_configs import create_lobby_bot_strategies


def test_create_lobby_bot_strategies_returns_expected_counts() -> None:
    assert len(create_lobby_bot_strategies("lobby-1")) == 1
    assert len(create_lobby_bot_strategies("lobby-2")) == 2
    assert len(create_lobby_bot_strategies("lobby-3")) == 3


def test_create_lobby_bot_strategies_returns_empty_for_unknown_lobby() -> None:
    assert create_lobby_bot_strategies("unknown-lobby") == []


def test_create_lobby_bot_strategies_returns_new_list_each_call() -> None:
    a = create_lobby_bot_strategies("lobby-1")
    b = create_lobby_bot_strategies("lobby-1")
    assert a is not b

import asyncio

import pytest
from fastapi import WebSocket

from app.protocol import InputMessage
from app.receivers import PlayerEventReceiver
from tests.conftest import WebsocketCallable


def test_read_input(make_websocket: WebsocketCallable) -> None:
    websocket: WebSocket = make_websocket(
        receive_json_side_effect=[
            {"type": "input", "seq": 1, "move": {"x": 1.0, "y": 0.0}}
        ]
    )

    async def handler(_: InputMessage) -> None:
        pass

    receiver = PlayerEventReceiver(websocket, handler)
    message = asyncio.run(receiver.read_input())

    assert message.seq == 1
    assert message.move.x == 1.0
    assert message.move.y == 0.0


def test_run_invokes_handler(make_websocket: WebsocketCallable) -> None:
    websocket: WebSocket = make_websocket(
        receive_json_side_effect=[
            {"type": "input", "seq": 0, "move": {"x": 0.0, "y": 1.0}}
        ]
    )
    called = {"value": False}

    async def handler(_: InputMessage) -> None:
        called["value"] = True
        raise RuntimeError("stop")

    receiver = PlayerEventReceiver(websocket, handler)

    with pytest.raises(RuntimeError, match="stop"):
        asyncio.run(receiver.run())

    assert called["value"] is True

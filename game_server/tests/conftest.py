from collections.abc import Callable, Iterable
from typing import cast
from unittest.mock import AsyncMock

import pytest
from fastapi import WebSocket

WebsocketCallable = Callable[..., WebSocket]


@pytest.fixture
def make_websocket() -> WebsocketCallable:
    """Factory for AsyncMock-backed WebSocket instances.

    Pass input messages via `receive_json_side_effect`, e.g.
    `make_websocket(receive_json_side_effect=[{"type": "input", ...}])`.
    """

    def build_websocket(
        *,
        receive_json_side_effect: Exception
        | Callable[..., object]
        | Iterable[object]
        | None = None,
        send_json_side_effect: Exception
        | Callable[..., object]
        | Iterable[object]
        | None = None,
    ) -> WebSocket:
        websocket = AsyncMock(spec=WebSocket)
        websocket.receive_json = AsyncMock(return_value={})
        websocket.send_json = AsyncMock(return_value=None)

        if receive_json_side_effect is not None:
            websocket.receive_json.side_effect = receive_json_side_effect
        if send_json_side_effect is not None:
            websocket.send_json.side_effect = send_json_side_effect

        return cast(WebSocket, websocket)

    return build_websocket

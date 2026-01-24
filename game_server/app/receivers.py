from __future__ import annotations

from collections.abc import Awaitable, Callable

from fastapi import WebSocket

from app.protocol import InputMessage


class PlayerEventReceiver:
    """Receive input events from a WebSocket."""

    def __init__(
        self,
        websocket: WebSocket,
        handler: Callable[[InputMessage], Awaitable[None]],
    ) -> None:
        self._websocket = websocket
        self._handler = handler

    async def run(self) -> None:
        """Read input messages and pass them to the provided handler."""
        while True:
            input_msg = await self.read_input()
            await self._handler(input_msg)

    async def read_input(self) -> InputMessage:
        """Read and validate the next input message from the socket."""
        while True:
            data = await self._websocket.receive_json()
            if not isinstance(data, dict):
                continue
            if data.get("type") != "input":
                continue
            try:
                input_msg = InputMessage.model_validate(data)
            except Exception:
                continue
            return input_msg

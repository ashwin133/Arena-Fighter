import asyncio
import json
import os
from typing import Any
from urllib.error import HTTPError
from urllib.parse import urljoin, urlparse, urlunparse
from urllib.request import Request, urlopen
from uuid import uuid4

import pytest
import websockets

BACKEND_BASE_URL = os.getenv("BACKEND_BASE_URL", "http://localhost:8000")
GAME_SERVER_WS_URL = os.getenv("GAME_SERVER_WS_URL")
DEFAULT_WS_BASE = "ws://localhost:8001"


@pytest.mark.docker
def test_game_server_websocket_broadcasts_snapshot() -> None:
    email = f"user-{uuid4().hex}@example.com"
    password = "TEST_PASSWORD"

    register_data = _post_json(
        f"{BACKEND_BASE_URL}/api/auth/register",
        {"email": email, "password": password},
    )
    access_token = register_data["access_token"]
    run_data = _post_json(
        f"{BACKEND_BASE_URL}/api/runs",
        payload={},
        headers={"Authorization": f"Bearer {access_token}"},
    )
    run_id = run_data["run_id"]
    game_token = run_data["game_token"]
    ws_path = run_data["ws_path"]
    ws_url = _resolve_ws_url(ws_path)

    asyncio.run(
        _assert_snapshot_broadcasted(
            game_token=game_token,
            run_id=run_id,
            ws_url=ws_url,
        )
    )


def _post_json(
    url: str,
    payload: dict[str, Any],
    headers: dict[str, str] | None = None,
) -> dict[str, Any]:
    body = json.dumps(payload).encode("utf-8")
    request_headers = {"Content-Type": "application/json"}
    if headers:
        request_headers.update(headers)
    request = Request(
        url,
        data=body,
        headers=request_headers,
        method="POST",
    )
    try:
        with urlopen(request, timeout=5) as response:
            response_body = response.read()
    except HTTPError as exc:
        raise AssertionError(f"POST {url} failed: {exc.code}") from exc

    return json.loads(response_body.decode("utf-8"))


async def _assert_snapshot_broadcasted(
    game_token: str,
    run_id: str,
    ws_url: str,
) -> None:
    async with websockets.connect(ws_url, open_timeout=5) as websocket:
        await websocket.send(
            json.dumps(
                {
                    "type": "hello",
                    "run_id": run_id,
                    "token": game_token,
                }
            )
        )

        welcome_raw = await asyncio.wait_for(websocket.recv(), timeout=5)
        welcome = json.loads(welcome_raw)
        assert welcome["type"] == "welcome"
        assert welcome["combat"]["player_radius"] > 0
        assert welcome["combat"]["gun_barrel_length"] > 0
        assert welcome["combat"]["projectile_radius"] > 0

        snapshot = await _receive_snapshot(websocket, timeout=5)
        assert snapshot["type"] == "snapshot"


async def _receive_snapshot(
    websocket: Any,
    timeout: float,
) -> dict[str, Any]:
    while True:
        message_raw = await asyncio.wait_for(websocket.recv(), timeout=timeout)
        message = json.loads(message_raw)
        if message.get("type") == "snapshot":
            return message


def _resolve_ws_url(ws_path: str) -> str:
    if ws_path.startswith(("ws://", "wss://")):
        return ws_path
    base_url = GAME_SERVER_WS_URL or DEFAULT_WS_BASE
    parsed = urlparse(base_url)
    scheme = "wss" if parsed.scheme in ("https", "wss") else "ws"
    netloc = parsed.netloc or parsed.path
    base = urlunparse((scheme, netloc, "/", "", "", ""))
    return urljoin(base, ws_path.lstrip("/"))

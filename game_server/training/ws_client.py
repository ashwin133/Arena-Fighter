"""WebSocket client for live deployment of a trained policy.

Authenticates against the backend, opens a WebSocket to the game server,
and runs the agent's policy in a real lobby. The browser client sees the
agent as another player.
"""

from __future__ import annotations

import json
import logging
from dataclasses import dataclass
from typing import Any

import httpx
import websockets
from gymnasium import spaces

from app.room.bot_models import BotControlOutput
from training.action_mapping import N_ACTIONS, action_to_control
from training.observation import ObservationBuilder
from training.snapshot_adapter import (
    control_output_to_input_message,
    extract_observation_inputs,
)

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class RunConfig:
    run_id: str
    ws_path: str
    game_token: str
    your_player_id: str


async def login(
    api_base_url: str, email: str, password: str, client: httpx.AsyncClient
) -> str:
    """POST /api/auth/login → access_token."""
    response = await client.post(
        f"{api_base_url}/api/auth/login",
        json={"email": email, "password": password},
    )
    response.raise_for_status()
    return response.json()["access_token"]


async def create_run(
    api_base_url: str,
    access_token: str,
    lobby_id: str,
    client: httpx.AsyncClient,
) -> dict[str, Any]:
    """POST /api/runs → {run_id, ws_path, game_token, ...}."""
    response = await client.post(
        f"{api_base_url}/api/runs",
        headers={"Authorization": f"Bearer {access_token}"},
        json={"lobby_id": lobby_id},
    )
    response.raise_for_status()
    return response.json()


class VisualizationClient:
    """Drive a trained policy against a live game server over WebSocket."""

    def __init__(
        self,
        ws_url: str,
        run_config: RunConfig,
        policy: Any,  # rl_sandbox.policy.base.BaseActionPolicy
        obs_builder: ObservationBuilder,
    ) -> None:
        self._ws_url = ws_url
        self._run_config = run_config
        self._policy = policy
        self._obs_builder = obs_builder
        self._action_space = spaces.Discrete(N_ACTIONS)
        self._seq = 0

    async def run(self, max_messages: int | None = None) -> None:
        """Connect to the WebSocket and run the policy loop until disconnect."""
        async with websockets.connect(self._ws_url) as ws:
            await ws.send(
                json.dumps(
                    {
                        "type": "hello",
                        "run_id": self._run_config.run_id,
                        "token": self._run_config.game_token,
                    }
                )
            )
            welcome_raw = await ws.recv()
            welcome = json.loads(welcome_raw)
            if welcome.get("type") != "welcome":
                raise RuntimeError(f"expected WELCOME, got {welcome}")
            your_id = welcome.get("your_id", self._run_config.your_player_id)
            logger.info(f"WELCOME received: player_id={your_id}")

            received = 0
            async for raw in ws:
                message = json.loads(raw)
                if message.get("type") != "snapshot":
                    continue
                control = self._decide(message, your_id)
                self._seq += 1
                await ws.send(
                    json.dumps(control_output_to_input_message(control, self._seq))
                )
                received += 1
                if max_messages is not None and received >= max_messages:
                    return

    def _decide(self, snapshot: dict[str, Any], own_id: str) -> BotControlOutput:
        inputs = extract_observation_inputs(snapshot, own_id)
        obs = self._obs_builder.build(**inputs)
        action_id = self._policy.choose_action(self._action_space, obs)
        return action_to_control(action_id)


async def login_and_create_run(
    api_base_url: str, email: str, password: str, lobby_id: str
) -> tuple[str, RunConfig]:
    """Convenience helper: login + create run; returns (access_token, RunConfig)."""
    async with httpx.AsyncClient(timeout=10.0) as client:
        token = await login(api_base_url, email, password, client)
        run = await create_run(api_base_url, token, lobby_id, client)
    return token, RunConfig(
        run_id=run["run_id"],
        ws_path=run["ws_path"],
        game_token=run["game_token"],
        your_player_id="",  # filled in from WELCOME
    )

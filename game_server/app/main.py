from __future__ import annotations

import asyncio
import logging
import os
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, WebSocket, WebSocketDisconnect, status
from pydantic import BaseModel

from app.game_objects.room import GameRoom
from app.logging_config import configure_logging
from app.protocol import ClientHandshakeMessage, WelcomeMessage
from app.room.arena import Arena
from app.room.config import CombatConfig, MovementConfig, RoundConfig
from app.settings import GameServerSettings
from app.tokens import GameTokenValidator, InvalidGameTokenError

configure_logging(os.getenv("GAME_SERVER_LOG_LEVEL", "INFO"))
logger = logging.getLogger(__name__)


class HealthResponse(BaseModel):
    """Health check payload for the game server."""

    status: str
    service: str


class GameServerLifespan:
    """Manage lifecycle hooks for starting and stopping the game room."""

    def __init__(self, settings: GameServerSettings) -> None:
        self._settings = settings

    @asynccontextmanager
    async def __call__(self, app: FastAPI) -> AsyncIterator[None]:
        arena = Arena(
            width=self._settings.arena_size,
            height=self._settings.arena_size,
        )
        movement_config = MovementConfig(
            player_speed=self._settings.player_speed,
            air_resistance=self._settings.air_resistance,
        )
        combat_config = CombatConfig(
            gun_rotation_speed_rad_per_sec=self._settings.gun_rotation_speed_rad_per_sec,
            fire_cooldown_seconds=self._settings.fire_cooldown_seconds,
            projectile_speed=self._settings.projectile_speed,
            projectile_radius=self._settings.projectile_radius,
            player_radius=self._settings.player_radius,
        )
        round_config = RoundConfig(
            round_length_seconds=self._settings.round_length_seconds
        )
        room = GameRoom(
            tick_hz=self._settings.tick_hz,
            snapshot_hz=self._settings.snapshot_hz,
            arena=arena,
            movement_config=movement_config,
            combat_config=combat_config,
            round_config=round_config,
            state_log_interval_seconds=self._settings.state_log_interval_seconds,
        )
        await room.start()
        app.state.room = room
        yield
        await room.stop()


settings = GameServerSettings()
token_validator = GameTokenValidator(settings)
lifespan = GameServerLifespan(settings)

app = FastAPI(title="arena-game-server", lifespan=lifespan)


@app.get("/health", response_model=HealthResponse)
async def health() -> HealthResponse:
    """Return a simple health status response."""
    return HealthResponse(status="ok", service="game_server")


@app.websocket("/ws")
async def websocket(websocket: WebSocket) -> None:
    """Handle the WebSocket handshake and run the input receive loop."""
    await websocket.accept()
    try:
        # Wait for the initial handshake message from client and validate JWT.
        client_handshake = await asyncio.wait_for(
            websocket.receive_json(),
            timeout=settings.client_handshake_timeout_seconds,
        )
        hello = ClientHandshakeMessage.model_validate(client_handshake)
        logger.debug("WS hello received: run_id=%s", hello.run_id)
    except asyncio.TimeoutError:
        logger.info(f"Handshake timeout from client: {websocket.client}")
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
        return
    except Exception:
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
        return

    try:
        player_id = token_validator.validate(hello.token, hello.run_id)
        logger.debug("WS token validated: player_id=%s", player_id)
    except InvalidGameTokenError:
        logger.info("WS token rejected for run_id=%s", hello.run_id)
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
        return

    room: GameRoom = websocket.app.state.room
    try:
        receiver = await room.register(hello.run_id, player_id, websocket)
    except ValueError:
        logger.info(
            "WS run_id mismatch: run_id=%s player_id=%s", hello.run_id, player_id
        )
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
        return

    await websocket.send_json(
        WelcomeMessage(
            your_id=player_id,
            tick_hz=settings.tick_hz,
            snapshot_hz=settings.snapshot_hz,
        ).model_dump()
    )
    await websocket.send_json(await room.build_snapshot_for(player_id))

    try:
        await receiver.run()
    except WebSocketDisconnect as exc:
        logger.info("WS disconnected: player_id=%s code=%s", player_id, exc.code)
    finally:
        await room.unregister(player_id)

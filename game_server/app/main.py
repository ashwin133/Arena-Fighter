from __future__ import annotations

import asyncio
import logging
import os
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, WebSocket, WebSocketDisconnect, status
from pydantic import BaseModel

from app.game_objects.room import GameRoom, RoomFullError
from app.logging_config import configure_logging
from app.protocol import ClientHandshakeMessage, WelcomeMessage
from app.room.arena import Arena
from app.room.combat_payload import combat_payload_from_config
from app.room.round_score_reporter import BackendRoundScoreReporter
from app.settings import GameServerSettings, load_settings
from app.tokens import GameTokenValidator, InvalidGameTokenError

configure_logging(os.getenv("GAME_SERVER_LOG_LEVEL", "INFO"))
logger = logging.getLogger(__name__)

LOBBY_MAX_PLAYERS: dict[str, int] = {
    "lobby-1": 4,
    "lobby-2": 8,
    "lobby-3": 12,
}
LOBBY_IDS = tuple(LOBBY_MAX_PLAYERS.keys())


class HealthResponse(BaseModel):
    """Health check payload for the game server."""

    status: str
    service: str


class GameServerLifespan:
    """Manage lifecycle hooks for starting and stopping the game room."""

    def __init__(self, settings: GameServerSettings) -> None:
        self._settings = settings
        self._lobby_bot_counts = settings.resolve_lobby_bot_counts(LOBBY_IDS)
        self._lobby_bot_difficulties = settings.resolve_lobby_bot_difficulties(
            LOBBY_IDS
        )

    def _build_room(self, lobby_id: str, max_players: int) -> GameRoom:
        """Build and configure a game room instance for a lobby id."""
        arena = Arena(
            width=self._settings.arena.width,
            height=self._settings.arena.height,
        )
        round_score_reporter = BackendRoundScoreReporter(
            backend_base_url=self._settings.backend_base_url,
            service_secret=self._settings.service_secret,
        )
        return GameRoom(
            run_id=lobby_id,
            max_players=max_players,
            tick_hz=self._settings.tick_hz,
            snapshot_hz=self._settings.snapshot_hz,
            arena=arena,
            movement_config=self._settings.movement,
            combat_config=self._settings.combat,
            round_config=self._settings.round,
            bot_count=self._lobby_bot_counts[lobby_id],
            bot_difficulty=self._lobby_bot_difficulties[lobby_id],
            round_score_reporter=round_score_reporter,
            state_log_interval_seconds=self._settings.state_log_interval_seconds,
        )

    @asynccontextmanager
    async def __call__(self, app: FastAPI) -> AsyncIterator[None]:
        rooms: dict[str, GameRoom] = {}
        for lobby_id, max_players in LOBBY_MAX_PLAYERS.items():
            room = self._build_room(lobby_id, max_players)
            await room.start()
            rooms[lobby_id] = room
        app.state.rooms = rooms
        yield
        for room in rooms.values():
            await room.stop()


settings = load_settings()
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
        logger.info("Handshake timeout from client: %s", websocket.client)
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
        return
    except Exception:
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
        return

    rooms: dict[str, GameRoom] = websocket.app.state.rooms
    room = rooms.get(hello.run_id)
    if room is None:
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
        return

    try:
        player_id = token_validator.validate(hello.token, hello.run_id)
        logger.debug("WS token validated: player_id=%s", player_id)
    except InvalidGameTokenError:
        logger.info("WS token rejected for run_id=%s", hello.run_id)
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
        return

    try:
        receiver = await room.register(hello.run_id, player_id, websocket)
    except RoomFullError:
        logger.info(
            "WS lobby full: run_id=%s player_id=%s max_players=%s",
            hello.run_id,
            player_id,
            room.max_players,
        )
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
        return
    except ValueError:
        logger.info(
            "WS run_id mismatch: run_id=%s player_id=%s", hello.run_id, player_id
        )
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
        return

    await websocket.send_json(
        WelcomeMessage(
            your_id=player_id,
            lobby_id=hello.run_id,
            max_players=room.max_players,
            tick_hz=settings.tick_hz,
            snapshot_hz=settings.snapshot_hz,
            combat=combat_payload_from_config(settings.combat),
        ).model_dump()
    )
    await websocket.send_json(await room.build_snapshot_for(player_id))

    try:
        await receiver.run()
    except WebSocketDisconnect as exc:
        logger.info("WS disconnected: player_id=%s code=%s", player_id, exc.code)
    finally:
        await room.unregister(player_id, websocket)

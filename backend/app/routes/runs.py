from dataclasses import dataclass

from fastapi import APIRouter, Body, Depends, HTTPException, status
from pydantic import BaseModel, Field

from app.auth.encrypter import JwtHandler
from app.auth.user_authenticators import UserAuthenticator
from app.db.models.user import User
from app.settings.backend_config import get_settings

router = APIRouter(prefix="/api/runs", tags=["runs"])


@dataclass(frozen=True)
class LobbyDefinition:
    """Static lobby metadata returned by the runs API."""

    lobby_id: str
    label: str
    max_players: int


DEFAULT_LOBBY_ID = "lobby-1"
LOBBIES: dict[str, LobbyDefinition] = {
    "lobby-1": LobbyDefinition(
        lobby_id="lobby-1", label="Lobby 1 (Duel Grounds)", max_players=4
    ),
    "lobby-2": LobbyDefinition(
        lobby_id="lobby-2", label="Lobby 2 (Skirmish)", max_players=8
    ),
    "lobby-3": LobbyDefinition(
        lobby_id="lobby-3", label="Lobby 3 (Mayhem)", max_players=12
    ),
    "agent-duel": LobbyDefinition(
        lobby_id="agent-duel", label="Agent Duel", max_players=2
    ),
}


class RunCreateRequest(BaseModel):
    """Request payload for selecting a lobby before websocket join."""

    lobby_id: str | None = Field(default=None, min_length=1, max_length=64)


class RunCreateResponse(BaseModel):
    """Response payload for creating/joining a lobby-backed run."""

    run_id: str
    lobby_id: str
    max_players: int
    ws_path: str
    game_token: str
    expires_in: int


class LobbyResponseItem(BaseModel):
    """Single lobby descriptor rendered by the client lobby selector."""

    lobby_id: str
    label: str
    max_players: int


class LobbyListResponse(BaseModel):
    """List of available lobbies for run creation."""

    lobbies: list[LobbyResponseItem]


def _resolve_default_lobby_id() -> str:
    """Resolve the configured default lobby while preserving backward compatibility."""
    configured_default = get_settings().default_run_id
    if configured_default in LOBBIES:
        return configured_default
    return DEFAULT_LOBBY_ID


@router.get("/lobbies", response_model=LobbyListResponse)
async def list_lobbies() -> LobbyListResponse:
    """Return static lobby definitions that users can join."""
    return LobbyListResponse(
        lobbies=[
            LobbyResponseItem(
                lobby_id=lobby.lobby_id,
                label=lobby.label,
                max_players=lobby.max_players,
            )
            for lobby in LOBBIES.values()
        ]
    )


@router.post("", response_model=RunCreateResponse, status_code=status.HTTP_201_CREATED)
async def create_run(
    payload: RunCreateRequest | None = Body(default=None),
    current_user: User = Depends(UserAuthenticator.get_current_user),
) -> RunCreateResponse:
    """Create a run and return its ws_path and short-lived game token."""
    settings = get_settings()
    requested_lobby_id = payload.lobby_id if payload is not None else None
    lobby_id = requested_lobby_id or _resolve_default_lobby_id()
    lobby = LOBBIES.get(lobby_id)
    if lobby is None:
        raise HTTPException(status_code=400, detail="Unknown lobby_id.")

    game_token = JwtHandler.create_game_token(current_user.id, lobby.lobby_id)
    return RunCreateResponse(
        run_id=lobby.lobby_id,
        lobby_id=lobby.lobby_id,
        max_players=lobby.max_players,
        ws_path=settings.game_server_ws_path,
        game_token=game_token,
        expires_in=settings.game_token_exp_seconds,
    )

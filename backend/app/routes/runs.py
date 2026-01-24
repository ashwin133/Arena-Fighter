from fastapi import APIRouter, Depends, status
from pydantic import BaseModel

from app.auth.encrypter import JwtHandler
from app.auth.user_authenticators import UserAuthenticator
from app.db.models.user import User
from app.settings.backend_config import get_settings

router = APIRouter(prefix="/api/runs", tags=["runs"])

DEFAULT_RUN_ID = "default-run"


class RunCreateResponse(BaseModel):
    run_id: str
    ws_url: str
    game_token: str
    expires_in: int


@router.post("", response_model=RunCreateResponse, status_code=status.HTTP_201_CREATED)
async def create_run(
    current_user: User = Depends(UserAuthenticator.get_current_user),
) -> RunCreateResponse:
    """Create a run and return its ws_url and short-lived game token."""
    settings = get_settings()
    run_id = DEFAULT_RUN_ID
    game_token = JwtHandler.create_game_token(current_user.id, run_id)
    return RunCreateResponse(
        run_id=run_id,
        ws_url=settings.game_server_ws_url,
        game_token=game_token,
        expires_in=settings.game_token_exp_seconds,
    )

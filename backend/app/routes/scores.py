from datetime import datetime

from fastapi import APIRouter, Depends, Header, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.user_authenticators import UserAuthenticator
from app.db.models.player_score import RUN_ID_MAX_LENGTH, PlayerScore
from app.db.models.user import USER_ID_LENGTH, User
from app.db.setup_db import get_db
from app.settings.backend_config import get_settings

router = APIRouter(prefix="/api/scores", tags=["scores"])
SERVICE_SECRET_HEADER = "X-SERVICE-SECRET"


class RoundScoreItem(BaseModel):
    """Single user score captured for a completed round."""

    user_id: str = Field(min_length=1, max_length=USER_ID_LENGTH)
    score: int


class RoundScoreIngestRequest(BaseModel):
    """Payload submitted by the game server when a minute-round ends."""

    run_id: str = Field(min_length=1, max_length=RUN_ID_MAX_LENGTH)
    scores: list[RoundScoreItem] = Field(min_length=1)


class RoundScoreIngestResponse(BaseModel):
    """Summary of persisted score rows."""

    saved_count: int


class ScoreHistoryItem(BaseModel):
    """Historical score entry for a user."""

    run_id: str
    score: int
    recorded_at: datetime


class ScoreHistoryResponse(BaseModel):
    """Response model for a player's historical score list."""

    scores: list[ScoreHistoryItem]


@router.post(
    "/round",
    response_model=RoundScoreIngestResponse,
    status_code=status.HTTP_201_CREATED,
)
async def ingest_round_scores(
    payload: RoundScoreIngestRequest,
    db: AsyncSession = Depends(get_db),
    service_secret: str | None = Header(default=None, alias=SERVICE_SECRET_HEADER),
) -> RoundScoreIngestResponse:
    """Persist round-end scores from the game server."""
    settings = get_settings()
    if service_secret != settings.service_secret:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid service secret",
        )

    rows = [
        PlayerScore(user_id=item.user_id, run_id=payload.run_id, score=item.score)
        for item in payload.scores
    ]
    db.add_all(rows)
    await db.commit()
    return RoundScoreIngestResponse(saved_count=len(rows))


@router.get("/history", response_model=ScoreHistoryResponse)
async def get_score_history(
    limit: int = Query(default=20, ge=1, le=100),
    current_user: User = Depends(UserAuthenticator.get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ScoreHistoryResponse:
    """Return historical round scores for the authenticated user."""
    result = await db.execute(
        select(PlayerScore)
        .where(PlayerScore.user_id == current_user.id)
        .order_by(PlayerScore.score.desc(), PlayerScore.recorded_at.desc())
        .limit(limit)
    )
    rows = list(result.scalars())
    return ScoreHistoryResponse(
        scores=[
            ScoreHistoryItem(
                run_id=row.run_id,
                score=row.score,
                recorded_at=row.recorded_at,
            )
            for row in rows
        ]
    )

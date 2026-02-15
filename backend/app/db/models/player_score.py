from datetime import datetime
from uuid import uuid4

from sqlalchemy import DateTime, ForeignKey, Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db.models.user import USER_ID_LENGTH
from app.db.setup_db import Base

PLAYER_SCORE_ID_LENGTH = 36
RUN_ID_MAX_LENGTH = 64


class PlayerScore(Base):
    """Persisted score snapshot captured at the end of a round."""

    __tablename__ = "player_scores"

    id: Mapped[str] = mapped_column(
        String(PLAYER_SCORE_ID_LENGTH),
        primary_key=True,
        default=lambda: str(uuid4()),
    )
    user_id: Mapped[str] = mapped_column(
        String(USER_ID_LENGTH),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    run_id: Mapped[str] = mapped_column(String(RUN_ID_MAX_LENGTH), nullable=False)
    score: Mapped[int] = mapped_column(Integer, nullable=False)
    recorded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

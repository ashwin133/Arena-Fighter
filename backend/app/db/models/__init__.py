"""ORM models package."""

# Import all models here to ensure they are registered with the Base metadata.
# so Alembic can detect them for migrations.
from app.db.models.player_score import PlayerScore
from app.db.models.user import User

__all__ = ["User", "PlayerScore"]

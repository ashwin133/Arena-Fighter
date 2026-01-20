"""ORM models package."""

# Import all models here to ensure they are registered with the Base metadata.
# so Alembic can detect them for migrations.
from app.db.models.user import User  # noqa: F401  # ensure model registers on Base

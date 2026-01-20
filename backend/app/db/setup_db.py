from collections.abc import AsyncIterator

from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm import DeclarativeBase

from app.settings.backend_config import get_settings


# NOTE: Imprortant that each db object is subclassed from this class so
# SQLAlchemy collects table metadata for Alembic autogenerate.
class Base(DeclarativeBase):
    """Base class for ORM models."""


def get_engine() -> AsyncEngine:
    settings = get_settings()
    return create_async_engine(settings.database_url, echo=settings.db_echo)


engine = get_engine()

# Creating a session factory means creating session instances can be done without re-specifying
# the engine configuration each time.
SessionLocal = async_sessionmaker(
    engine,
    class_=AsyncSession,
    ## Ensures after commit, objects keep their attribute values in memory,
    # if this was True, attributes would be expired and require a refresh from DB queries.
    expire_on_commit=False,
)


async def get_db() -> AsyncIterator[AsyncSession]:
    """FastAPI dependency that provides a scoped async DB session."""
    async with SessionLocal() as session:
        yield session

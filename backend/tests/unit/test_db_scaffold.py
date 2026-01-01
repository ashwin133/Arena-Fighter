import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import SessionLocal


@pytest.mark.asyncio
async def test_db_session_is_async_session() -> None:
    async with SessionLocal() as session:
        assert isinstance(session, AsyncSession)

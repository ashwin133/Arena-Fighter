from collections.abc import AsyncIterator, Callable

import pytest
import pytest_asyncio
from alembic.config import Config
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.db.setup_db import Base, get_db
from app.main import app
from app.utils.file_system_utils import FileSystemUtils


@pytest.fixture
def alembic_config_factory() -> Callable[[str], Config]:
    """Return a factory for Alembic configs bound to a DB URL.

    Use this in tests that need to run Alembic migrations against a specific
    database URL (e.g., integration tests that call `command.upgrade`).
    Alembic's `Config` object holds the target DB URL and script location, so
    tests must supply a per-test config to avoid accidentally migrating the
    wrong database.

    Example:
        cfg = alembic_config_factory("sqlite+aiosqlite:///./test.db")
        command.upgrade(cfg, "head")
    """
    backend_root = FileSystemUtils.backend_root()

    def _make_config(db_url: str) -> Config:
        cfg = Config(str(backend_root / "alembic.ini"))
        cfg.set_main_option("sqlalchemy.url", db_url)
        cfg.set_main_option("script_location", str(backend_root / "alembic"))
        return cfg

    return _make_config


async def _override_get_db(engine) -> AsyncIterator[AsyncSession]:
    TestingSessionLocal = async_sessionmaker(
        engine, class_=AsyncSession, expire_on_commit=False
    )
    async with TestingSessionLocal() as session:
        yield session


@pytest_asyncio.fixture
async def client(tmp_path) -> AsyncIterator[AsyncClient]:
    db_url = f"sqlite+aiosqlite:///{tmp_path / 'test.db'}"
    engine = create_async_engine(db_url)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    async def override_get_db():
        async for session in _override_get_db(engine):
            yield session

    app.dependency_overrides[get_db] = override_get_db
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac

    app.dependency_overrides.clear()
    await engine.dispose()

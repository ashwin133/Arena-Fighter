import asyncio
import logging
import os
from collections.abc import Callable

import asyncpg
import pytest
from alembic.config import Config
from pytest import MonkeyPatch
from sqlalchemy.engine.url import URL, make_url

from alembic import command

logger = logging.getLogger(__name__)


class PostgresMigrationTestUtils:
    """Helper utilities for Postgres migration tests."""

    @staticmethod
    def build_db_url() -> str:
        """Construct a Postgres DSN from env or sensible defaults."""
        driver = os.getenv("POSTGRES_DRIVER", "postgresql+asyncpg")
        user = os.getenv("POSTGRES_USER", "postgres")
        password = os.getenv("POSTGRES_PASSWORD", "postgres")
        host = os.getenv("POSTGRES_HOST", "127.0.0.1")
        port = os.getenv("POSTGRES_PORT", "5432")
        db = os.getenv("POSTGRES_DB", "arena")
        return os.getenv(
            "DATABASE_URL", f"{driver}://{user}:{password}@{host}:{port}/{db}"
        )

    @staticmethod
    def require_postgres_url(db_url: str) -> str:
        url = make_url(db_url)
        if not url.drivername.startswith("postgresql"):
            pytest.fail(f"Expected a Postgres DATABASE_URL, got '{url.drivername}'")
        return db_url

    @staticmethod
    def dsn_with_password(url: URL) -> str:
        """Render a SQLAlchemy URL with the password unmasked for asyncpg."""
        return url.render_as_string(hide_password=False)

    @staticmethod
    async def table_exists(db_url: str, table: str) -> bool:
        url = make_url(db_url).set(drivername="postgresql")
        conn = await asyncpg.connect(PostgresMigrationTestUtils.dsn_with_password(url))
        try:
            row = await conn.fetchrow("SELECT to_regclass($1) AS exists_table", table)
            return row and row["exists_table"] is not None
        finally:
            await conn.close()


@pytest.mark.docker
def test_alembic_upgrade_creates_users_table_postgres(
    monkeypatch: MonkeyPatch,
    alembic_config_factory: Callable[[str], Config],
) -> None:
    """Ensure migrations run against Postgres and create the users table."""
    db_url = PostgresMigrationTestUtils.require_postgres_url(
        PostgresMigrationTestUtils.build_db_url()
    )
    monkeypatch.setenv("DATABASE_URL", db_url)
    logger.info("Using DATABASE_URL=%s for Postgres migration test", db_url)

    cfg = alembic_config_factory(db_url)
    try:
        command.upgrade(cfg, "head")
    except Exception as exc:
        pytest.fail(f"Alembic upgrade failed likely as Postgres db not running: {exc}")

    assert asyncio.run(PostgresMigrationTestUtils.table_exists(db_url, "users"))
    assert asyncio.run(PostgresMigrationTestUtils.table_exists(db_url, "player_scores"))

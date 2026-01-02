import asyncio
import logging
import os
from typing import Any

import asyncpg
import pytest
from alembic import command
from alembic.config import Config
from pytest import MonkeyPatch
from sqlalchemy.engine.url import URL, make_url

from app.utils.file_system_utils import FileSystemUtils

logger = logging.getLogger(__name__)


def _build_db_url() -> str:
    """Construct a Postgres DSN from env or sensible defaults."""
    driver = os.getenv("POSTGRES_DRIVER", "postgresql+asyncpg")
    user = os.getenv("POSTGRES_USER", "postgres")
    password = os.getenv("POSTGRES_PASSWORD", "postgres")
    host = os.getenv("POSTGRES_HOST", "127.0.0.1")
    port = os.getenv("POSTGRES_PORT", "5432")
    db = os.getenv("POSTGRES_DB", "arena")
    return os.getenv("DATABASE_URL", f"{driver}://{user}:{password}@{host}:{port}/{db}")


def _dsn_with_password(url: URL) -> str:
    """Render a SQLAlchemy URL with the password unmasked for asyncpg."""
    return url.render_as_string(hide_password=False)


def _make_config(db_url: str) -> Config:
    cfg = Config(str(FileSystemUtils.backend_root() / "alembic.ini"))
    cfg.set_main_option("sqlalchemy.url", db_url)
    cfg.set_main_option(
        "script_location", str(FileSystemUtils.backend_root() / "alembic")
    )
    return cfg


async def _table_exists(db_url: str, table: str) -> bool:
    url = make_url(db_url).set(drivername="postgresql")
    conn = await asyncpg.connect(_dsn_with_password(url))
    try:
        row = await conn.fetchrow("SELECT to_regclass($1) AS exists_table", table)
        return row and row["exists_table"] is not None
    finally:
        await conn.close()


@pytest.mark.docker
def test_alembic_upgrade_creates_users_table_postgres(
    monkeypatch: MonkeyPatch,
) -> None:
    """Ensure migrations run against Postgres and create the users table."""
    db_url = _build_db_url()
    monkeypatch.setenv("DATABASE_URL", db_url)
    logger.info("Using DATABASE_URL=%s for Postgres migration test", db_url)

    cfg = _make_config(db_url)
    try:
        command.upgrade(cfg, "head")
    except Exception as exc:
        pytest.fail(
            f"Alembic upgrade failed likely as postgreSQL db not running: {exc}"
        )

    assert asyncio.run(_table_exists(db_url, "users"))

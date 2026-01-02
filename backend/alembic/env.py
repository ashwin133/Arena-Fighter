import asyncio
import os
from logging.config import fileConfig

from sqlalchemy import create_engine, pool
from sqlalchemy.engine import Connection, Engine, make_url
from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine

from alembic import context
from app.db import models  # noqa: F401 ensure models populate Base.metadata
from app.db.setup_db import Base

# NOTE: When adding new models, import their modules (or expose them in
# app/db/models/__init__.py) so Alembic autogenerate/check can see the tables.
config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata


def _configured_url() -> str:
    """Return DB URL, preferring DATABASE_URL env."""
    env_url = os.getenv("DATABASE_URL")
    config_url = config.get_main_option("sqlalchemy.url")
    url = env_url or config_url
    if url is None:
        raise RuntimeError("DATABASE_URL not set and sqlalchemy.url missing")
    config.set_main_option("sqlalchemy.url", url)
    return url


def _configure_and_run(connection: Connection | None, url: str | None = None) -> None:
    context.configure(
        connection=connection,
        url=url,
        target_metadata=target_metadata,
        literal_binds=connection is None,
        dialect_opts={"paramstyle": "named"} if connection is None else None,
        compare_type=True,
    )
    with context.begin_transaction():
        context.run_migrations()


async def run_migrations_online() -> None:
    """Run migrations with a live connection.

    Alembic's migration API is synchronous. For SQLite URLs using the async
    driver (`+aiosqlite`), we strip the async driver and use a sync engine so
    Alembic gets a plain Connection. For other async URLs (e.g., asyncpg),
    we open an async engine and hand Alembic a sync connection via run_sync.
    """
    url = _configured_url()
    url_obj = make_url(url)

    if url_obj.drivername.endswith("+aiosqlite"):
        sync_url = url_obj.set(drivername="sqlite")
        sync_engine: Engine = create_engine(sync_url)
        with sync_engine.connect() as connection:
            _configure_and_run(connection)
        sync_engine.dispose()
        return

    async_engine: AsyncEngine = create_async_engine(url, poolclass=pool.NullPool)

    async with async_engine.connect() as connection:
        await connection.run_sync(_configure_and_run)
    await async_engine.dispose()


if context.is_offline_mode():
    _configure_and_run(connection=None, url=_configured_url())
else:
    asyncio.run(run_migrations_online())

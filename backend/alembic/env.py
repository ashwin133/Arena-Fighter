import asyncio
from logging.config import fileConfig
import os

from alembic import context
from sqlalchemy import create_engine, pool
from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import create_async_engine

from app.db.setup_db import Base
from app.db import models  # noqa: F401 ensure models populate Base.metadata

# NOTE: When adding new models, import their modules (or expose them in
# app/db/models/__init__.py) so Alembic autogenerate/check can see the tables.
config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata


def _configured_url() -> str:
    """Return DB URL, preferring DATABASE_URL env."""
    env_url = os.getenv("DATABASE_URL")
    url = env_url or config.get_main_option("sqlalchemy.url")
    config.set_main_option("sqlalchemy.url", url)
    return url


def run_migrations_offline() -> None:
    """Run migrations without connecting to the database."""
    url = _configured_url()
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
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
        engine = create_engine(sync_url)
        with engine.connect() as connection:
            context.configure(
                connection=connection,
                target_metadata=target_metadata,
                compare_type=True,
            )
            with context.begin_transaction():
                context.run_migrations()
        engine.dispose()
        return

    engine = create_async_engine(url, poolclass=pool.NullPool)

    async with engine.connect() as connection:
        await connection.run_sync(
            lambda conn: context.configure(
                connection=conn, target_metadata=target_metadata, compare_type=True
            )
        )
        await connection.run_sync(lambda conn: context.begin_transaction().__enter__())
        await connection.run_sync(lambda conn: context.run_migrations())
        await connection.run_sync(
            lambda conn: conn.commit() if conn.in_transaction() else None
        )
    await engine.dispose()


if context.is_offline_mode():
    run_migrations_offline()
else:
    asyncio.run(run_migrations_online())

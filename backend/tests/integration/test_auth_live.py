import asyncio
import os
from pathlib import Path
from uuid import uuid4

import asyncpg
import pytest
import requests
from alembic.config import Config
from sqlalchemy.engine.url import make_url

from alembic import command

BASE_URL = os.getenv("BACKEND_BASE_URL", "http://localhost:8000")


@pytest.mark.docker
def test_auth_live_flow() -> None:
    _ensure_migrations()
    email = f"user-{uuid4().hex}@example.com"
    password = "TEST_PASSWORD"

    register = requests.post(
        f"{BASE_URL}/api/auth/register",
        json={"email": email, "password": password},
        timeout=5,
    )
    register.raise_for_status()
    register_data = register.json()
    assert register_data["user"]["email"] == email
    assert register_data["access_token"]

    login = requests.post(
        f"{BASE_URL}/api/auth/login",
        json={"email": email, "password": password},
        timeout=5,
    )
    login.raise_for_status()
    login_data = login.json()
    assert login_data["access_token"]

    me = requests.get(
        f"{BASE_URL}/api/auth/me",
        headers={"Authorization": f"Bearer {login_data['access_token']}"},
        timeout=5,
    )
    me.raise_for_status()
    me_data = me.json()
    assert me_data["email"] == email

    db_url = requests.get(f"{BASE_URL}/debug/db/debug/url", timeout=5)
    db_url.raise_for_status()
    assert db_url.json()["database_url"].startswith("postgresql")

    cleanup_url = _build_db_url()
    if cleanup_url.startswith("postgresql"):
        asyncio.run(_delete_user_if_present(cleanup_url, email))


async def _delete_user_if_present(db_url: str, email: str) -> None:
    url = make_url(db_url).set(drivername="postgresql")
    conn = await asyncpg.connect(url.render_as_string(hide_password=False))
    try:
        row = await conn.fetchrow(
            "SELECT 1 AS present FROM users WHERE email=$1", email
        )
        if row is not None:
            await conn.execute("DELETE FROM users WHERE email=$1", email)
    finally:
        await conn.close()


def _ensure_migrations() -> None:
    db_url = _build_db_url()
    cfg = _make_config(db_url)
    command.upgrade(cfg, "head")


def _build_db_url() -> str:
    driver = os.getenv("POSTGRES_DRIVER", "postgresql+asyncpg")
    user = os.getenv("POSTGRES_USER", "postgres")
    password = os.getenv("POSTGRES_PASSWORD", "postgres")
    host = os.getenv("POSTGRES_HOST", "127.0.0.1")
    port = os.getenv("POSTGRES_PORT", "5432")
    db = os.getenv("POSTGRES_DB", "arena")
    return os.getenv(
        "MIGRATIONS_DATABASE_URL", f"{driver}://{user}:{password}@{host}:{port}/{db}"
    )


def _make_config(db_url: str) -> Config:
    backend_root = Path(__file__).resolve().parents[2]
    cfg = Config(str(backend_root / "alembic.ini"))
    cfg.set_main_option("sqlalchemy.url", db_url)
    cfg.set_main_option("script_location", str(backend_root / "alembic"))
    return cfg

import asyncio
import os
from collections.abc import Callable
from uuid import uuid4

import asyncpg
import pytest
import requests
from alembic.config import Config
from sqlalchemy.engine.url import make_url

from alembic import command
from app.settings.backend_config import get_settings

BASE_URL = os.getenv("BACKEND_BASE_URL", "http://localhost:8000")

DATABASE_URL = get_settings().database_url


@pytest.mark.docker
def test_auth_live_flow(
    alembic_config_factory: Callable[[str], Config],
) -> None:
    _ensure_migrations(alembic_config_factory)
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

    db_driver = requests.get(f"{BASE_URL}/db/url", timeout=5)
    db_driver.raise_for_status()
    assert db_driver.json()["database_driver"].startswith("postgresql")

    if DATABASE_URL.startswith("postgresql"):
        asyncio.run(_delete_user_if_present(DATABASE_URL, email))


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


def _ensure_migrations(alembic_config_factory: Callable[[str], Config]) -> None:
    cfg = alembic_config_factory(DATABASE_URL)
    command.upgrade(cfg, "head")

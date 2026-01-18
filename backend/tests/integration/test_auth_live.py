import asyncio
import os
from uuid import uuid4

import asyncpg
import pytest
import requests
from sqlalchemy.engine.url import make_url

BASE_URL = os.getenv("BACKEND_BASE_URL", "http://localhost:8000")
EXPECTED_DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql+asyncpg://postgres:postgres@postgres:5432/arena",
)


@pytest.mark.docker
def test_auth_live_flow() -> None:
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
    assert db_url.json()["database_url"] == EXPECTED_DATABASE_URL

    if EXPECTED_DATABASE_URL.startswith("postgresql"):
        asyncio.run(_delete_user_if_present(EXPECTED_DATABASE_URL, email))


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

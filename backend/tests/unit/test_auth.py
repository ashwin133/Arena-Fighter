import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_using_offline_db(client: AsyncClient) -> None:
    r = await client.get("/db/url")
    assert r.status_code == 200
    data = r.json()
    assert data["database_driver"].startswith("sqlite")


@pytest.mark.asyncio
async def test_register_login_me_flow(client: AsyncClient) -> None:
    email = "user@example.com"
    password = "supersecret"

    # Register
    r = await client.post(
        "/api/auth/register", json={"email": email, "password": password}
    )
    assert r.status_code == 201
    data = r.json()
    assert data["user"]["email"] == email
    assert data["token_type"] == "bearer"

    # Login
    r2 = await client.post(
        "/api/auth/login", json={"email": email, "password": password}
    )
    assert r2.status_code == 200
    login_data = r2.json()
    assert login_data["user"]["email"] == email
    assert login_data["access_token"]

    # Me
    headers = {"Authorization": f"Bearer {login_data['access_token']}"}
    r3 = await client.get("/api/auth/me", headers=headers)
    assert r3.status_code == 200
    me_data = r3.json()
    assert me_data["email"] == email


@pytest.mark.asyncio
async def test_register_duplicate_email_fails(client: AsyncClient) -> None:
    email = "user2@example.com"
    password = "anothersecret"

    first = await client.post(
        "/api/auth/register", json={"email": email, "password": password}
    )
    assert first.status_code == 201

    dup = await client.post(
        "/api/auth/register", json={"email": email, "password": password}
    )
    assert dup.status_code == 400


@pytest.mark.asyncio
async def test_login_invalid_credentials(client: AsyncClient) -> None:
    email = "user3@example.com"
    password = "supersecret"

    await client.post("/api/auth/register", json={"email": email, "password": password})

    bad = await client.post(
        "/api/auth/login", json={"email": email, "password": "wrong"}
    )
    assert bad.status_code == 401

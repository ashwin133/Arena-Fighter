from typing import AsyncIterator

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.db.setup_db import Base, get_db
from app.main import app


async def _override_get_db(engine) -> AsyncIterator[AsyncSession]:
    TestingSessionLocal = async_sessionmaker(
        engine, class_=AsyncSession, expire_on_commit=False
    )
    async with TestingSessionLocal() as session:
        yield session


@pytest_asyncio.fixture
async def client(tmp_path) -> AsyncIterator[AsyncClient]:
    db_url = f"sqlite+aiosqlite:///{tmp_path / 'auth.db'}"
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


@pytest.mark.asyncio
async def test_using_offline_db(client: AsyncClient) -> None:
    r = await client.get("/debug/db/url")
    assert r.status_code == 200
    data = r.json()
    assert data["database_url"].startswith("sqlite")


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

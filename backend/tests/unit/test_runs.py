import jwt
import pytest
from httpx import AsyncClient

from app.settings.backend_config import get_settings


@pytest.mark.asyncio
async def test_create_run_returns_game_token(client: AsyncClient) -> None:
    email = "runner@example.com"
    password = "supersecret"

    register = await client.post(
        "/api/auth/register", json={"email": email, "password": password}
    )
    assert register.status_code == 201
    access_token = register.json()["access_token"]

    headers = {"Authorization": f"Bearer {access_token}"}
    runs = await client.post("/api/runs", headers=headers)
    assert runs.status_code == 201
    data = runs.json()

    settings = get_settings()
    assert data["run_id"] == settings.default_run_id
    assert data["ws_path"] == settings.game_server_ws_path
    assert data["expires_in"] == settings.game_token_exp_seconds
    assert data["game_token"]

    payload = jwt.decode(
        data["game_token"],
        settings.jwt_secret,
        algorithms=[settings.jwt_algorithm],
    )
    assert payload[settings.jwt_id_field]
    assert payload["run_id"] == settings.default_run_id

import jwt
import pytest
from httpx import AsyncClient

from app.routes.runs import DEFAULT_LOBBY_ID, LOBBIES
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
    assert data["run_id"] == DEFAULT_LOBBY_ID
    assert data["lobby_id"] == DEFAULT_LOBBY_ID
    assert data["max_players"] == LOBBIES[DEFAULT_LOBBY_ID].max_players
    assert data["ws_path"] == settings.game_server_ws_path
    assert data["expires_in"] == settings.game_token_exp_seconds
    assert data["game_token"]

    payload = jwt.decode(
        data["game_token"],
        settings.jwt_secret,
        algorithms=[settings.jwt_algorithm],
    )
    assert payload[settings.jwt_id_field]
    assert payload["run_id"] == DEFAULT_LOBBY_ID


@pytest.mark.asyncio
@pytest.mark.parametrize("lobby_id", ["lobby-2", "agent-duel"])
async def test_create_run_returns_selected_lobby_details(
    client: AsyncClient, lobby_id: str
) -> None:
    email = "runner-lobby@example.com"
    password = "supersecret"

    register = await client.post(
        "/api/auth/register", json={"email": email, "password": password}
    )
    assert register.status_code == 201
    access_token = register.json()["access_token"]

    headers = {"Authorization": f"Bearer {access_token}"}
    runs = await client.post("/api/runs", headers=headers, json={"lobby_id": lobby_id})
    assert runs.status_code == 201
    data = runs.json()
    assert data["run_id"] == lobby_id
    assert data["lobby_id"] == lobby_id
    assert data["max_players"] == LOBBIES[lobby_id].max_players


@pytest.mark.asyncio
async def test_create_run_rejects_unknown_lobby(client: AsyncClient) -> None:
    email = "runner-bad-lobby@example.com"
    password = "supersecret"

    register = await client.post(
        "/api/auth/register", json={"email": email, "password": password}
    )
    assert register.status_code == 201
    access_token = register.json()["access_token"]

    headers = {"Authorization": f"Bearer {access_token}"}
    runs = await client.post("/api/runs", headers=headers, json={"lobby_id": "missing"})
    assert runs.status_code == 400
    assert runs.json()["detail"] == "Unknown lobby_id."


@pytest.mark.asyncio
async def test_list_lobbies_returns_defined_lobbies(client: AsyncClient) -> None:
    response = await client.get("/api/runs/lobbies")
    assert response.status_code == 200
    payload = response.json()
    assert [item["lobby_id"] for item in payload["lobbies"]] == list(LOBBIES.keys())

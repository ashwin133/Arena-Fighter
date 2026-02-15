import pytest
from httpx import AsyncClient

from app.settings.backend_config import get_settings


async def _register_user(
    client: AsyncClient,
    email: str,
    password: str = "supersecret",
) -> tuple[str, str]:
    response = await client.post(
        "/api/auth/register",
        json={"email": email, "password": password},
    )
    assert response.status_code == 201
    payload = response.json()
    return payload["access_token"], payload["user"]["id"]


@pytest.mark.asyncio
async def test_record_round_scores_requires_service_secret(client: AsyncClient) -> None:
    _, user_id = await _register_user(client, "score-secret@example.com")

    response = await client.post(
        "/api/scores/round",
        json={"run_id": "run-1", "scores": [{"user_id": user_id, "score": 3}]},
    )

    assert response.status_code == 401


@pytest.mark.asyncio
async def test_record_round_scores_and_fetch_history(client: AsyncClient) -> None:
    token_a, user_a = await _register_user(client, "score-a@example.com")
    token_b, user_b = await _register_user(client, "score-b@example.com")

    settings = get_settings()
    ingest = await client.post(
        "/api/scores/round",
        json={
            "run_id": "run-abc",
            "scores": [
                {"user_id": user_a, "score": 7},
                {"user_id": user_b, "score": -2},
            ],
        },
        headers={"X-Service-Secret": settings.service_secret},
    )

    assert ingest.status_code == 201
    assert ingest.json() == {"saved_count": 2}

    history_a = await client.get(
        "/api/scores/history",
        headers={"Authorization": f"Bearer {token_a}"},
    )
    assert history_a.status_code == 200
    data_a = history_a.json()
    assert len(data_a["scores"]) == 1
    assert data_a["scores"][0]["score"] == 7
    assert data_a["scores"][0]["run_id"] == "run-abc"

    history_b = await client.get(
        "/api/scores/history?limit=1",
        headers={"Authorization": f"Bearer {token_b}"},
    )
    assert history_b.status_code == 200
    data_b = history_b.json()
    assert len(data_b["scores"]) == 1
    assert data_b["scores"][0]["score"] == -2
    assert data_b["scores"][0]["run_id"] == "run-abc"


@pytest.mark.asyncio
async def test_score_history_returns_top_scores_all_time(client: AsyncClient) -> None:
    token, user_id = await _register_user(client, "score-top@example.com")
    settings = get_settings()

    ingest = await client.post(
        "/api/scores/round",
        json={
            "run_id": "run-top",
            "scores": [
                {"user_id": user_id, "score": 1},
            ],
        },
        headers={"X-Service-Secret": settings.service_secret},
    )
    assert ingest.status_code == 201

    ingest_2 = await client.post(
        "/api/scores/round",
        json={
            "run_id": "run-top-2",
            "scores": [
                {"user_id": user_id, "score": 9},
            ],
        },
        headers={"X-Service-Secret": settings.service_secret},
    )
    assert ingest_2.status_code == 201

    history = await client.get(
        "/api/scores/history?limit=2",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert history.status_code == 200
    data = history.json()
    assert [entry["score"] for entry in data["scores"]] == [9, 1]


@pytest.mark.asyncio
async def test_score_history_limit_validation(client: AsyncClient) -> None:
    token, _ = await _register_user(client, "score-limit@example.com")

    response = await client.get(
        "/api/scores/history?limit=0",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 422

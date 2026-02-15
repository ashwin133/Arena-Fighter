import asyncio
import json
from urllib.request import Request

from app.room.round_score_reporter import (
    BackendRoundScoreReporter,
    NoOpRoundScoreReporter,
    RoundScoreBatch,
    RoundScoreItem,
)


def test_no_op_round_score_reporter_accepts_submit_and_close() -> None:
    reporter = NoOpRoundScoreReporter()

    async def run_report() -> None:
        reporter.submit(
            RoundScoreBatch(
                run_id="run-123",
                scores=[RoundScoreItem(user_id="player-1", score=5)],
            )
        )
        await reporter.close()

    asyncio.run(run_report())


def test_backend_round_score_reporter_submits_payload(
    monkeypatch,
) -> None:
    reporter = BackendRoundScoreReporter(
        backend_base_url="http://backend:8000",
        service_secret="service-secret",
    )
    captured: dict[str, object] = {}

    def fake_send_request(request: Request) -> None:
        captured["url"] = request.full_url
        captured["headers"] = dict(request.headers)
        payload = request.data
        assert isinstance(payload, (bytes, bytearray))
        captured["body"] = json.loads(bytes(payload).decode("utf-8"))

    monkeypatch.setattr(reporter, "_send_request", fake_send_request)

    async def run_report() -> None:
        reporter.submit(
            RoundScoreBatch(
                run_id="run-123",
                scores=[RoundScoreItem(user_id="player-1", score=5)],
            )
        )
        await reporter.close()

    asyncio.run(run_report())

    assert captured["url"] == "http://backend:8000/api/scores/round"
    headers = captured["headers"]
    assert isinstance(headers, dict)
    assert headers["X-service-secret"] == "service-secret"
    body = captured["body"]
    assert body == {
        "run_id": "run-123",
        "scores": [{"user_id": "player-1", "score": 5}],
    }


def test_backend_round_score_reporter_ignores_unconfigured_submit() -> None:
    reporter = BackendRoundScoreReporter(
        backend_base_url="",
        service_secret="",
    )

    async def run_report() -> None:
        reporter.submit(
            RoundScoreBatch(
                run_id="run-123",
                scores=[RoundScoreItem(user_id="player-1", score=5)],
            )
        )
        await reporter.close()

    asyncio.run(run_report())

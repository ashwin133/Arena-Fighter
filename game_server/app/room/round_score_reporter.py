import asyncio
import json
import logging
from abc import ABC, abstractmethod
from dataclasses import dataclass
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

logger = logging.getLogger(__name__)
SERVICE_SECRET_HEADER = "X-SERVICE-SECRET"


@dataclass(frozen=True)
class RoundScoreItem:
    """Single player score captured at round end."""

    user_id: str
    score: int


@dataclass(frozen=True)
class RoundScoreBatch:
    """Round score payload sent to the backend."""

    run_id: str
    scores: list[RoundScoreItem]


class RoundScoreReporter(ABC):
    """Abstract round score reporter interface used by the room ticker."""

    @abstractmethod
    def submit(self, batch: RoundScoreBatch) -> None:
        """Submit a completed round score payload."""

    @abstractmethod
    async def close(self) -> None:
        """Wait for outstanding score report tasks to finish."""


class NoOpRoundScoreReporter(RoundScoreReporter):
    """No-op reporter used when score persistence is not configured."""

    def submit(self, batch: RoundScoreBatch) -> None:
        """Discard a round score payload."""
        _ = batch

    async def close(self) -> None:
        """Complete immediately because there are no background tasks."""
        return None


class BackendRoundScoreReporter(RoundScoreReporter):
    """Asynchronously post round score snapshots to the backend API."""

    def __init__(
        self,
        backend_base_url: str,
        service_secret: str,
        timeout_seconds: float = 2.0,
    ) -> None:
        self._backend_base_url = backend_base_url.rstrip("/")
        self._service_secret = service_secret
        self._timeout_seconds = timeout_seconds
        self._tasks: set[asyncio.Task[None]] = set()

    def submit(self, batch: RoundScoreBatch) -> None:
        if not self._backend_base_url or not self._service_secret:
            logger.warning(
                "Round score reporting skipped because reporter is unconfigured"
            )
            return

        task = asyncio.create_task(self._send(batch))
        self._tasks.add(task)
        task.add_done_callback(self._tasks.discard)

    async def close(self) -> None:
        if not self._tasks:
            return
        await asyncio.gather(*list(self._tasks), return_exceptions=True)

    async def _send(self, batch: RoundScoreBatch) -> None:
        payload = json.dumps(
            {
                "run_id": batch.run_id,
                "scores": [
                    {"user_id": item.user_id, "score": item.score}
                    for item in batch.scores
                ],
            }
        ).encode("utf-8")
        request = Request(
            f"{self._backend_base_url}/api/scores/round",
            data=payload,
            headers={
                "Content-Type": "application/json",
                SERVICE_SECRET_HEADER: self._service_secret,
            },
            method="POST",
        )
        try:
            await asyncio.to_thread(self._send_request, request)
            logger.info(
                "Round scores persisted: run_id=%s players=%s",
                batch.run_id,
                len(batch.scores),
            )
        except Exception:
            logger.exception(
                "Failed to persist round scores: run_id=%s players=%s",
                batch.run_id,
                len(batch.scores),
            )

    def _send_request(self, request: Request) -> None:
        try:
            with urlopen(request, timeout=self._timeout_seconds) as response:
                if response.status < 200 or response.status >= 300:
                    raise RuntimeError(f"Unexpected status code {response.status}")
        except (HTTPError, URLError) as exc:
            raise RuntimeError("Round score request failed") from exc

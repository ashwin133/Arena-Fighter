"""One replaceable frame shared by the local trainer and viewer API."""

import logging
from pathlib import Path
from time import monotonic, time

from pydantic import BaseModel
from rl_sandbox.models.training import EpisodeContext

from training.arena_env import ArenaSnapshot
from training.recording import RecordedStep


class LiveFrame(BaseModel):
    context: EpisodeContext
    frame: ArenaSnapshot
    step: RecordedStep
    total_reward: float


class LivePublisher:
    def __init__(self, directory: Path, fps: int = 15) -> None:
        self.directory = directory
        self.interval = 1 / fps
        self.next_capture = 0.0

    def due(self) -> bool:
        """Check viewer interest at most once per frame interval."""
        now = monotonic()
        if now < self.next_capture:
            return False
        self.next_capture = now + self.interval
        try:
            return time() - (self.directory / "watch").stat().st_mtime < 2
        except OSError:
            return False

    def publish(
        self,
        context: EpisodeContext,
        frame: ArenaSnapshot,
        step: RecordedStep,
        total_reward: float,
    ) -> None:
        packet = LiveFrame(
            context=context, frame=frame, step=step, total_reward=total_reward
        )
        temporary = self.directory / "live.tmp"
        try:
            temporary.write_text(packet.model_dump_json(), encoding="utf-8")
            temporary.replace(self.directory / "live.json")
        except OSError:
            logging.exception("Disabling live preview after a write failure")
            self.next_capture = float("inf")

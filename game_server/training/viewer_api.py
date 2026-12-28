"""Local development API. Run from game_server with python -m training.viewer_api."""

import argparse
import re
from datetime import datetime
from pathlib import Path
from time import time
from zipfile import BadZipFile

import uvicorn
from fastapi import FastAPI, HTTPException
from fastapi.middleware.gzip import GZipMiddleware
from pydantic import BaseModel
from rl_sandbox.models.training import EpisodeContext, EpisodeMetrics, EvalResult

from training.live import LiveFrame
from training.persistence import (
    RecordingReader,
    RunManifest,
    episode_context,
    episode_key,
)
from training.recording import RecordedEpisode


class RunSummary(BaseModel):
    run_id: str
    created_at: datetime


class EpisodeSummary(BaseModel):
    key: str
    context: EpisodeContext


class RunIndex(BaseModel):
    complete: bool
    manifest: RunManifest
    episodes: list[EpisodeSummary]


def create_app(root: Path) -> FastAPI:
    app = FastAPI(title="Arena Fighter training viewer")
    app.add_middleware(GZipMiddleware, minimum_size=1024, compresslevel=3)

    def open_run(run_id: str) -> RecordingReader:
        directory = root / run_id
        if not re.fullmatch("[0-9a-f]{32}", run_id) or directory.is_symlink():
            raise HTTPException(404, "Unknown run")
        try:
            reader = RecordingReader(directory)
        except FileNotFoundError as exc:
            raise HTTPException(404, "Unknown run") from exc
        except ValueError as exc:
            raise HTTPException(422, "Invalid run manifest") from exc
        if reader.manifest.run_id != run_id:
            raise HTTPException(422, "Run identity mismatch")
        return reader

    @app.get("/viewer/runs")
    def runs() -> list[RunSummary]:
        summaries = []
        for path in root.glob("*/manifest.json"):
            try:
                manifest = open_run(path.parent.name).manifest
            except HTTPException:
                continue
            summaries.append(
                RunSummary(run_id=manifest.run_id, created_at=manifest.created_at)
            )
        return sorted(summaries, key=lambda run: run.created_at, reverse=True)

    @app.get("/viewer/runs/{run_id}")
    def index(run_id: str) -> RunIndex:
        reader = open_run(run_id)
        return RunIndex(
            complete=(reader.directory / "metrics.jsonl").exists(),
            manifest=reader.manifest,
            episodes=[
                EpisodeSummary(key=episode_key(context), context=context)
                for context in reader.list_episodes()
            ],
        )

    @app.get("/viewer/runs/{run_id}/live")
    def live(run_id: str) -> LiveFrame | None:
        reader = open_run(run_id)
        if not reader.manifest.live or (reader.directory / "metrics.jsonl").exists():
            return None
        (reader.directory / "watch").touch()
        path = reader.directory / "live.json"
        try:
            if time() - path.stat().st_mtime < 2:
                return LiveFrame.model_validate_json(path.read_bytes())
        except FileNotFoundError:
            pass
        return None

    @app.get("/viewer/runs/{run_id}/metrics")
    def metrics(run_id: str) -> list[EpisodeMetrics | EvalResult]:
        reader = open_run(run_id)
        try:
            return reader.read_metrics()
        except FileNotFoundError:
            return []
        except ValueError as exc:
            raise HTTPException(422, "Invalid metrics") from exc

    @app.get("/viewer/runs/{run_id}/episodes/{key}")
    def episode(run_id: str, key: str) -> RecordedEpisode:
        reader = open_run(run_id)
        try:
            context = episode_context(key)
        except ValueError as exc:
            raise HTTPException(404, "Unknown episode") from exc
        try:
            return reader.read_episode(context)
        except FileNotFoundError as exc:
            raise HTTPException(404, "Unknown episode") from exc
        except (ValueError, KeyError, BadZipFile, EOFError) as exc:
            raise HTTPException(422, "Invalid episode archive") from exc

    return app


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--runs", type=Path, default=Path("models/runs"))
    parser.add_argument("--port", type=int, default=8011)
    args = parser.parse_args()
    uvicorn.run(create_app(args.runs), host="127.0.0.1", port=args.port)

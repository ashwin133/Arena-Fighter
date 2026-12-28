"""Run metadata, episode discovery and direct access to individual games."""

import re
from datetime import datetime
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, Field, TypeAdapter
from rl_sandbox.envs.registry import EnvSpec
from rl_sandbox.models.training import (
    EpisodeContext,
    EpisodeMetrics,
    EvalResult,
    TrainingResult,
)
from rl_sandbox.models.training import TrainingConfig as AlgoConfig

from training.config import TrainingConfig as ArenaConfig
from training.episode_file import read_archive, write_archive
from training.recording import RecordedEpisode


class RunManifest(BaseModel):
    schema_version: Literal[1]
    run_id: str
    created_at: datetime
    arena_version: str
    rl_sandbox_version: str
    arena: ArenaConfig
    algorithm: AlgoConfig
    episodes_per_batch: int = Field(default=1, gt=0)
    movement_entropy_weight: float = Field(default=0.0, ge=0, allow_inf_nan=False)
    environment: EnvSpec
    init_model: str | None
    eval_interval: int | None
    eval_episodes: int
    final_eval: bool
    record_every: int | None = Field(gt=0)
    record_evaluations: bool
    live: bool = False
    diagnostics: bool = False


def episode_key(context: EpisodeContext) -> str:
    index = f"{context.episode_idx:06d}"
    if context.mode == "training":
        return f"{index}-training"
    if context.evaluation_idx is None:
        raise ValueError("Missing evaluation index")
    batch = "final" if context.is_final else "periodic"
    return f"{index}-{batch}-{context.evaluation_idx:04d}"


def episode_context(key: str) -> EpisodeContext:
    """Accept only canonical keys emitted by the writer, never a user-supplied path."""
    match = re.fullmatch(r"([0-9]+)-(training|periodic|final)(?:-([0-9]+))?", key)
    if not match:
        raise ValueError("Invalid episode key")
    index, batch, game = match.groups()
    if batch == "training":
        context = EpisodeContext("training", int(index))
    elif game is not None:
        context = EpisodeContext(
            "evaluation", int(index), int(game), is_final=batch == "final"
        )
    else:
        raise ValueError("Missing evaluation index")
    if episode_key(context) != key:
        raise ValueError("Invalid episode key")
    return context


class RecordingWriter:
    def __init__(self, root: Path, manifest: RunManifest) -> None:
        self.run_id = manifest.run_id
        self.directory = root / self.run_id
        (self.directory / "episodes").mkdir(parents=True)
        (self.directory / "manifest.json").write_text(
            manifest.model_dump_json(indent=2), encoding="utf-8"
        )

    def write_episode(self, episode: RecordedEpisode) -> None:
        path = self.directory / "episodes" / f"{episode_key(episode.context)}.npz"
        write_archive(path, self.run_id, episode)

    def write_metrics(self, result: TrainingResult) -> None:
        """The trainer returns all episode metrics and batch summaries at run end."""
        temporary = self.directory / "metrics.tmp"
        with temporary.open("w", encoding="utf-8") as output:
            for metric in result.episodes:
                print(metric.model_dump_json(), file=output)
            for evaluation in result.evaluations:
                print(evaluation.model_dump_json(), file=output)
        temporary.replace(self.directory / "metrics.jsonl")


class RecordingReader:
    def __init__(self, directory: Path) -> None:
        self.directory = directory
        self.manifest = RunManifest.model_validate_json(
            (directory / "manifest.json").read_bytes()
        )

    def list_episodes(self) -> list[EpisodeContext]:
        episodes = []
        for path in (self.directory / "episodes").glob("*.npz"):
            if path.is_symlink():
                continue
            try:
                episodes.append(episode_context(path.stem))
            except ValueError:
                continue
        return sorted(
            episodes,
            key=lambda c: (
                c.episode_idx,
                c.mode == "evaluation",
                c.is_final,
                c.evaluation_idx,
            ),
        )

    def read_episode(self, context: EpisodeContext) -> RecordedEpisode:
        path = self.directory / "episodes" / f"{episode_key(context)}.npz"
        if path.is_symlink():
            raise FileNotFoundError(path)
        return read_archive(path, self.manifest.run_id, context)

    def read_metrics(self) -> list[EpisodeMetrics | EvalResult]:
        metric = TypeAdapter(EpisodeMetrics | EvalResult)
        with (self.directory / "metrics.jsonl").open(encoding="utf-8") as source:
            return [metric.validate_json(line) for line in source]

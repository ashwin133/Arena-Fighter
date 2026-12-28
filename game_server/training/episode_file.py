"""Lossless numerical columns for one episode. Never load pickled objects."""

import json
from collections.abc import Sequence
from dataclasses import asdict
from pathlib import Path
from typing import TypeVar

import numpy as np
from rl_sandbox.models.training import EpisodeContext

from app.protocol import PlayerSnapshot, ProjectileSnapshot
from app.room.round_phase import RoundPhase
from training.arena_env import ArenaSnapshot
from training.diagnostics import Decision
from training.recording import RecordedEpisode, RecordedStep

Entity = TypeVar("Entity", PlayerSnapshot, ProjectileSnapshot)


def _entity_columns(
    prefix: str, model: type[Entity], groups: Sequence[tuple[Entity, ...]]
) -> dict[str, np.ndarray]:
    """Flatten variable-size frames, retaining each frame's entity count."""
    entities = [entity for group in groups for entity in group]
    columns = {f"{prefix}_count": np.array([len(group) for group in groups])}
    for name in model.model_fields:
        columns[f"{prefix}_{name}"] = np.array(
            [getattr(entity, name) for entity in entities]
        )
    return columns


def _entity_groups(
    data: np.lib.npyio.NpzFile, prefix: str, model: type[Entity]
) -> list[tuple[Entity, ...]]:
    counts = data[f"{prefix}_count"].tolist()
    fields = list(model.model_fields)
    columns = [data[f"{prefix}_{name}"].tolist() for name in fields]
    entities = [
        model.model_validate(dict(zip(fields, row, strict=True)))
        for row in zip(*columns, strict=True)
    ]
    if any(count < 0 for count in counts) or sum(counts) != len(entities):
        raise ValueError(f"Invalid {prefix} counts")
    groups = []
    offset = 0
    for count in counts:
        groups.append(tuple(entities[offset : offset + count]))
        offset += count
    return groups


def _validate(episode: RecordedEpisode) -> None:
    if len(episode.frames) != len(episode.steps) + 1:
        raise ValueError("Expected an initial frame and one frame per step")
    if any(frame.tick != index for index, frame in enumerate(episode.frames)):
        raise ValueError("Missing or out-of-order frame")
    if not (episode.terminated or episode.truncated):
        raise ValueError("Incomplete episode")


def _decision_columns(steps: list[RecordedStep]) -> dict[str, np.ndarray]:
    decisions = [step.decision for step in steps if step.decision is not None]
    if not decisions:
        return {}
    if len(decisions) != len(steps):
        raise ValueError("Missing decision in episode")
    return {
        "observation": np.asarray([d.observation for d in decisions], dtype=np.float32),
        "probs": np.asarray([d.probs for d in decisions], dtype=np.float32),
    }


def _read_steps(data: np.lib.npyio.NpzFile) -> list[RecordedStep]:
    actions = data["action"].tolist()
    rewards = data["reward"].tolist()
    decisions: list[Decision | None] = [None] * len(actions)
    if "probs" in data or "observation" in data:
        decisions = [
            Decision(tuple(obs), tuple(probs))
            for obs, probs in zip(
                data["observation"].tolist(), data["probs"].tolist(), strict=True
            )
        ]
    return [
        RecordedStep(action, reward, decision)
        for action, reward, decision in zip(actions, rewards, decisions, strict=True)
    ]


def write_archive(path: Path, run_id: str, episode: RecordedEpisode) -> None:
    _validate(episode)
    frames = episode.frames
    metadata = dict(
        run_id=run_id,
        context=asdict(episode.context),
        terminated=episode.terminated,
        truncated=episode.truncated,
    )
    # Publish only once the zip directory is complete.
    temporary = path.with_suffix(".tmp")
    with temporary.open("wb") as output:
        np.savez_compressed(
            output,
            metadata=json.dumps(metadata),
            **_decision_columns(episode.steps),
            action=[step.action for step in episode.steps],
            reward=[step.reward for step in episode.steps],
            tick=[frame.tick for frame in frames],
            elapsed_seconds=[frame.elapsed_seconds for frame in frames],
            phase=[frame.phase.value for frame in frames],
            **_entity_columns(
                "player", PlayerSnapshot, [frame.players for frame in frames]
            ),
            **_entity_columns(
                "projectile",
                ProjectileSnapshot,
                [frame.projectiles for frame in frames],
            ),
        )
    temporary.replace(path)


def read_archive(path: Path, run_id: str, context: EpisodeContext) -> RecordedEpisode:
    with np.load(path, allow_pickle=False) as data:
        metadata = json.loads(data["metadata"].item())
        if metadata["run_id"] != run_id or metadata["context"] != asdict(context):
            raise ValueError("Recording identity does not match requested episode")
        frames = [
            ArenaSnapshot(tick, elapsed, RoundPhase(phase), players, projectiles)
            for tick, elapsed, phase, players, projectiles in zip(
                data["tick"].tolist(),
                data["elapsed_seconds"].tolist(),
                data["phase"].tolist(),
                _entity_groups(data, "player", PlayerSnapshot),
                _entity_groups(data, "projectile", ProjectileSnapshot),
                strict=True,
            )
        ]
        steps = _read_steps(data)
    episode = RecordedEpisode(
        context,
        frames,
        steps,
        terminated=metadata["terminated"],
        truncated=metadata["truncated"],
    )
    _validate(episode)
    return episode

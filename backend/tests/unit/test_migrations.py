from collections.abc import Callable
from pathlib import Path

from alembic.config import Config
from pytest import MonkeyPatch
from sqlalchemy import create_engine, inspect

from alembic import command
from app.settings.backend_config import get_settings


def test_alembic_upgrade_creates_users_table(
    tmp_path: Path,
    monkeypatch: MonkeyPatch,
    alembic_config_factory: Callable[[str], Config],
) -> None:
    """Ensure Alembic migrations create the users table."""
    db_path = tmp_path / "test.db"
    db_url = f"sqlite+aiosqlite:///{db_path}"
    monkeypatch.setenv("DATABASE_URL", db_url)
    get_settings.cache_clear()

    cfg = alembic_config_factory(db_url)
    command.upgrade(cfg, "head")

    engine = create_engine(f"sqlite:///{db_path}")
    insp = inspect(engine)
    table_names = set(insp.get_table_names())
    assert "users" in table_names
    assert "player_scores" in table_names
    columns = {col["name"] for col in insp.get_columns("users")}
    assert {"id", "email", "password_hash", "created_at"} <= columns
    score_columns = {col["name"] for col in insp.get_columns("player_scores")}
    assert {"id", "user_id", "run_id", "score", "recorded_at"} <= score_columns


def test_alembic_downgrade_removes_users_table(
    tmp_path: Path,
    monkeypatch: MonkeyPatch,
    alembic_config_factory: Callable[[str], Config],
) -> None:
    """Ensure downgrade base drops the users table."""
    db_path = tmp_path / "test.db"
    db_url = f"sqlite+aiosqlite:///{db_path}"
    monkeypatch.setenv("DATABASE_URL", db_url)
    get_settings.cache_clear()

    cfg = alembic_config_factory(db_url)
    command.upgrade(cfg, "head")
    command.downgrade(cfg, "base")

    engine = create_engine(f"sqlite:///{db_path}")
    insp = inspect(engine)
    table_names = set(insp.get_table_names())
    assert "users" not in table_names
    assert "player_scores" not in table_names

from pathlib import Path

from alembic.config import Config
from pytest import MonkeyPatch
from sqlalchemy import create_engine, inspect

from alembic import command
from app.config import get_settings


def _make_config(db_url: str) -> Config:
    cfg = Config(str(Path(__file__).resolve().parents[2] / "alembic.ini"))
    cfg.set_main_option("sqlalchemy.url", db_url)
    cfg.set_main_option(
        "script_location", str(Path(__file__).resolve().parents[2] / "alembic")
    )
    return cfg


def test_alembic_upgrade_creates_users_table(
    tmp_path: Path, monkeypatch: MonkeyPatch
) -> None:
    """Ensure Alembic migrations create the users table."""
    db_path = tmp_path / "test.db"
    db_url = f"sqlite+aiosqlite:///{db_path}"
    monkeypatch.setenv("DATABASE_URL", db_url)
    get_settings.cache_clear()

    cfg = _make_config(db_url)
    command.upgrade(cfg, "head")

    engine = create_engine(f"sqlite:///{db_path}")
    insp = inspect(engine)
    assert "users" in insp.get_table_names()
    columns = {col["name"] for col in insp.get_columns("users")}
    assert {"id", "email", "password_hash", "created_at"} <= columns


def test_alembic_downgrade_removes_users_table(
    tmp_path: Path, monkeypatch: MonkeyPatch
) -> None:
    """Ensure downgrade base drops the users table."""
    db_path = tmp_path / "test.db"
    db_url = f"sqlite+aiosqlite:///{db_path}"
    monkeypatch.setenv("DATABASE_URL", db_url)
    get_settings.cache_clear()

    cfg = _make_config(db_url)
    command.upgrade(cfg, "head")
    command.downgrade(cfg, "base")

    engine = create_engine(f"sqlite:///{db_path}")
    insp = inspect(engine)
    assert "users" not in insp.get_table_names()

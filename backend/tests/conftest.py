from collections.abc import Callable

import pytest
from alembic.config import Config

from app.utils.file_system_utils import FileSystemUtils


@pytest.fixture
def alembic_config_factory() -> Callable[[str], Config]:
    """Return a factory for Alembic configs bound to a DB URL.

    Use this in tests that need to run Alembic migrations against a specific
    database URL (e.g., integration tests that call `command.upgrade`).
    Alembic's `Config` object holds the target DB URL and script location, so
    tests must supply a per-test config to avoid accidentally migrating the
    wrong database.

    Example:
        cfg = alembic_config_factory("sqlite+aiosqlite:///./test.db")
        command.upgrade(cfg, "head")
    """
    backend_root = FileSystemUtils.backend_root()

    def _make_config(db_url: str) -> Config:
        cfg = Config(str(backend_root / "alembic.ini"))
        cfg.set_main_option("sqlalchemy.url", db_url)
        cfg.set_main_option("script_location", str(backend_root / "alembic"))
        return cfg

    return _make_config

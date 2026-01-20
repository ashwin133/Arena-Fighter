from functools import lru_cache
from pathlib import Path


class FileSystemUtils:
    """Utility functions for filesystem applications."""

    @staticmethod
    @lru_cache()
    def backend_root() -> Path:
        """Return the absolute path to the backend/ directory."""
        return Path(__file__).resolve().parents[2]

from functools import lru_cache
from importlib import metadata
from fastapi import FastAPI

app = FastAPI(title="arena-backend")


@lru_cache(maxsize=1)
def get_app_version() -> str:
    """Return the application version from package metadata"""
    return metadata.version("arena-backend")


@app.get("/api/health")
async def health() -> dict[str, str]:
    """Simple health endpoint for the backend service.

    Returns a tiny JSON payload indicating the service is alive.
    """
    return {"status": "ok", "service": "backend", "version": get_app_version()}

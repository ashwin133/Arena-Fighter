from contextlib import asynccontextmanager
from functools import lru_cache
from importlib import metadata

from fastapi import FastAPI

from app.db import engine
from app.routes.test_db import router as test_db_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Ensures the DB engine is properly disposed on shutdown."""
    yield
    await engine.dispose()


app = FastAPI(title="arena-backend", lifespan=lifespan)
app.include_router(test_db_router)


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

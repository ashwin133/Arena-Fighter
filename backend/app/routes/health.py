from functools import lru_cache
from importlib import metadata

from fastapi import APIRouter
from pydantic import BaseModel
from sqlalchemy.engine.url import make_url

from app.settings.backend_config import get_settings

router = APIRouter()


class HealthResponse(BaseModel):
    status: str
    service: str
    version: str


class DatabaseDriverResponse(BaseModel):
    database_driver: str


@lru_cache(maxsize=1)
def get_app_version() -> str:
    """Return the application version from package metadata."""
    return metadata.version("arena-backend")


@router.get("/api/health", response_model=HealthResponse)
async def health() -> HealthResponse:
    """Simple health endpoint for the backend service."""
    return HealthResponse(
        status="ok",
        service="backend",
        version=get_app_version(),
    )


@router.get("/db/url", response_model=DatabaseDriverResponse)
async def db_url() -> DatabaseDriverResponse:
    """Return the configured database backend (e.g., postgresql, sqlite)."""
    settings = get_settings()
    driver = make_url(settings.database_url).drivername
    return DatabaseDriverResponse(database_driver=driver)

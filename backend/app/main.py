from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.db.setup_db import engine
from app.routes.auth import router as auth_router
from app.routes.health import router as health_router
from app.routes.runs import router as runs_router
from app.routes.scores import router as scores_router
from app.settings.backend_config import get_settings
from app.settings.logging_config import configure_logging

settings = get_settings()
configure_logging(settings.log_level)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Ensures the DB engine is properly disposed on shutdown."""
    yield
    await engine.dispose()


app = FastAPI(title="arena-backend", lifespan=lifespan)
app.include_router(health_router)
app.include_router(auth_router)
app.include_router(runs_router)
app.include_router(scores_router)

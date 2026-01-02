from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.db.setup_db import engine
from app.routes.debug_db import router as debug_db_router
from app.routes.health import router as health_router


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Ensures the DB engine is properly disposed on shutdown."""
    yield
    await engine.dispose()


app = FastAPI(title="arena-backend", lifespan=lifespan)
app.include_router(health_router)
app.include_router(debug_db_router)

from typing import Any

from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.db.setup_db import get_db

router = APIRouter(prefix="/debug/db", tags=["debug-db"])


@router.get("/debug/reachable")
async def reachable(db: AsyncSession = Depends(get_db)) -> dict[str, str]:
    """Check DB connectivity."""
    try:
        await db.execute(text("SELECT 1"))
        return {"db_status": "reachable"}
    except Exception as exc:
        return {"db_status": "unreachable", "error": str(exc)}


@router.post("/debug/insert")
async def insert(message: str, db: AsyncSession = Depends(get_db)) -> dict[str, Any]:
    """Insert a message into the debug table."""
    try:
        await db.execute(
            text(
                "CREATE TABLE IF NOT EXISTS test_echo ("
                + "id INTEGER PRIMARY KEY,"
                + "message TEXT NOT NULL"
                + ")"
            )
        )
        await db.execute(
            text("INSERT INTO test_echo (message) VALUES (:message)"),
            {"message": message},
        )
        await db.commit()
        return {"status": "inserted", "message": message}
    except Exception as exc:
        return {"error": str(exc)}


@router.get("/debug/get")
async def get(db: AsyncSession = Depends(get_db)) -> dict[str, Any]:
    """Fetch all messages from the debug table."""
    try:
        await db.execute(
            text(
                "CREATE TABLE IF NOT EXISTS test_echo ("
                + "id INTEGER PRIMARY KEY,"
                + "message TEXT NOT NULL"
                + ")"
            )
        )
        result = await db.execute(text("SELECT * from test_echo"))
        rows = [dict(r._mapping) for r in result]
        return {"status": "retrieved", "data": rows}
    except Exception as exc:
        return {"error": str(exc)}


@router.get("/debug/url")
async def url() -> dict[str, str]:
    """Return the configured database URL for debugging."""
    settings = get_settings()
    return {"database_url": settings.database_url}

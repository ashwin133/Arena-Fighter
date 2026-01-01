from typing import Any

from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_db

router = APIRouter(prefix="/test/db", tags=["test-db"])


@router.get("/reachable")
async def test_db_reachable(db: AsyncSession = Depends(get_db)) -> dict[str, str]:
    """Test endpoint to verify DB connectivity."""
    try:
        await db.execute(text("SELECT 1"))
        return {"db_status": "reachable"}
    except Exception as e:
        return {"db_status": "unreachable", "error": str(e)}


@router.post("/insert")
async def test_db_insert(
    message: str, db: AsyncSession = Depends(get_db)
) -> dict[str, Any]:
    """Test endpoint to insert a message into the database."""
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
    except Exception as e:
        return {"error": str(e)}


@router.get("/get")
async def test_db_get(db: AsyncSession = Depends(get_db)) -> dict[str, Any]:
    """Test endpoint to retrieve messages from the database."""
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
    except Exception as e:
        return {"error": str(e)}

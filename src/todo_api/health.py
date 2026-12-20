"""Health check routes: one for the container, one that proves the database link."""

from typing import Annotated

import asyncpg
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel

from todo_api.pool import get_pool

router = APIRouter()


class HealthRead(BaseModel):
    """Body of GET /health and GET /health/db."""

    status: str


@router.get("/health")
async def health() -> HealthRead:
    """Report that the app is up. Used by the container healthcheck."""
    return HealthRead(status="ok")


@router.get("/health/db")
async def health_db(pool: Annotated[asyncpg.Pool, Depends(get_pool)]) -> HealthRead:
    """Report that the app can run a query on Postgres."""
    try:
        value = await pool.fetchval("SELECT 1")
    except (OSError, asyncpg.PostgresError) as error:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "database unavailable") from error
    if value != 1:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "database gave a wrong answer")
    return HealthRead(status="ok")

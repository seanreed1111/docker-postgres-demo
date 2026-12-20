"""FastAPI dependency that hands a route the database pool."""

import asyncpg
from fastapi import Request


def get_pool(request: Request) -> asyncpg.Pool:
    """Return the pool the lifespan stored on the app."""
    pool = request.app.state.pool
    if not isinstance(pool, asyncpg.Pool):
        msg = "the database pool is not open"
        raise TypeError(msg)
    return pool

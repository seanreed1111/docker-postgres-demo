"""Postgres connection pool and schema."""

import asyncpg

from todo_api.retry import connect_with_retry
from todo_api.settings import Settings, read_secret

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS notes (
    id    BIGSERIAL PRIMARY KEY,
    text  TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
)
"""


async def open_pool(settings: Settings) -> asyncpg.Pool:
    """Open a pool to Postgres, retrying while the database is still starting."""
    password = read_secret(settings.database_password_file).get_secret_value()

    async def connect() -> asyncpg.Pool:
        created = await asyncpg.create_pool(
            host=settings.database_host,
            port=settings.database_port,
            database=settings.database_name,
            user=settings.database_user,
            password=password,
            min_size=1,
            max_size=5,
        )
        if not isinstance(created, asyncpg.Pool):
            msg = "asyncpg.create_pool did not return a Pool"
            raise TypeError(msg)
        return created

    pool = await connect_with_retry(
        connect,
        retry_on=(OSError, asyncpg.PostgresConnectionError, asyncpg.CannotConnectNowError),
    )
    async with pool.acquire() as connection:
        await connection.execute(SCHEMA_SQL)
    return pool

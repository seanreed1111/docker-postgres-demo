"""FastAPI application factory. Run with: uvicorn todo_api.main:create_app --factory."""

from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from todo_api.db import open_pool
from todo_api.health import router as health_router
from todo_api.notes import router as notes_router
from todo_api.settings import Settings


def create_app(settings: Settings | None = None) -> FastAPI:
    """Build the app. The database pool opens at startup and closes at shutdown."""
    active = settings or Settings()

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncGenerator[None]:
        app.state.pool = await open_pool(active)
        try:
            yield
        finally:
            await app.state.pool.close()

    docs_url = "/docs" if active.shows_api_docs else None
    app = FastAPI(
        title=active.app_name,
        lifespan=lifespan,
        docs_url=docs_url,
        redoc_url=None,
        openapi_url="/openapi.json" if active.shows_api_docs else None,
    )
    app.include_router(health_router)
    app.include_router(notes_router)
    return app

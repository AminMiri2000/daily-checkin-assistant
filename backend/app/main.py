"""Builds the web application. Start it with ``uvicorn --factory app.main:create_app``."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api import health
from app.config.questions import load_questions
from app.config.settings import Settings, get_settings
from app.infrastructure.database.engine import create_engine


def create_app(settings: Settings | None = None) -> FastAPI:
    """Create the app. Tests pass their own settings."""
    settings = settings or get_settings()

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        app.state.questions = load_questions()
        app.state.engine = create_engine(settings)
        yield
        await app.state.engine.dispose()

    app = FastAPI(title="Daily check-in assistant", lifespan=lifespan)
    app.include_router(health.router)
    return app

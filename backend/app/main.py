"""Builds the web application. Start it with ``uvicorn --factory app.main:create_app``."""

import os
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api import check_ins, health, speech
from app.api.errors import add_error_handlers
from app.application.reader import ReplyReader
from app.application.service import CheckInService
from app.application.transcriber import Transcriber
from app.config.providers import load_providers
from app.config.questions import load_questions
from app.config.settings import Settings, get_settings
from app.infrastructure.ai.factory import create_chain, create_transcriber
from app.infrastructure.database.engine import create_engine
from app.infrastructure.database.store import PostgresCheckInStore


def create_app(
    settings: Settings | None = None,
    reader: ReplyReader | None = None,
    transcriber: Transcriber | None = None,
) -> FastAPI:
    """Create the app. Tests pass their own settings and a reader that needs no AI."""
    settings = settings or get_settings()
    reader = reader or _create_reader(settings)
    transcriber = transcriber or create_transcriber(
        settings.speech_provider,
        load_providers(settings.providers_file),
        os.environ,
        timeout_seconds=settings.ai_timeout_seconds,
    )
    questions = load_questions()

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        engine = create_engine(settings)
        app.state.engine = engine
        app.state.service = CheckInService(PostgresCheckInStore(engine), reader, questions)
        yield
        await engine.dispose()

    app = FastAPI(title="Daily check-in assistant", lifespan=lifespan)
    app.state.questions = questions
    app.state.transcriber = transcriber
    app.include_router(health.router)
    app.include_router(check_ins.router)
    app.include_router(speech.router)
    add_error_handlers(app)
    return app


def _create_reader(settings: Settings) -> ReplyReader:
    return create_chain(
        settings.ai_provider_names,
        load_providers(settings.providers_file),
        os.environ,
        timeout_seconds=settings.ai_timeout_seconds,
        max_concurrent=settings.ai_max_concurrent,
    )

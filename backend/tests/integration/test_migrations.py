import asyncio
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config

from app.config.settings import Settings, get_settings

pytestmark = pytest.mark.integration


async def test_migrations_match_the_tables_and_can_be_undone(
    settings: Settings, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("DATABASE_URL", settings.database_url)
    get_settings.cache_clear()
    config = Config(Path(__file__).parents[2] / "alembic.ini")

    # Alembic starts its own event loop, so it runs in another thread.
    await asyncio.to_thread(command.upgrade, config, "head")
    await asyncio.to_thread(command.check, config)  # fails if a table has no migration
    await asyncio.to_thread(command.downgrade, config, "base")
    await asyncio.to_thread(command.upgrade, config, "head")

    get_settings.cache_clear()

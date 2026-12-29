import pytest
from fastapi.testclient import TestClient

from app.config.settings import Settings
from app.main import create_app
from tests.fakes import ScriptedReader


@pytest.mark.integration
def test_ready_when_the_database_answers(settings: Settings) -> None:
    with TestClient(create_app(settings, ScriptedReader({}))) as client:
        assert client.get("/api/health/ready").json() == {"status": "ok"}


def test_live_but_not_ready_without_a_database() -> None:
    unreachable = Settings(database_url="postgresql+asyncpg://nobody:x@localhost:1/none")
    with TestClient(create_app(unreachable, ScriptedReader({}))) as client:
        assert client.get("/api/health/live").status_code == 200
        assert client.get("/api/health/ready").status_code == 503

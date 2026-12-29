"""The speech address, without a database or a real speech service."""

from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient

from app.api.speech import MAX_AUDIO_BYTES
from app.application.transcriber import Transcriber, TranscriberUnavailableError
from app.config.settings import Settings
from app.main import create_app
from tests.fakes import ScriptedReader

WEBM = {"Content-Type": "audio/webm;codecs=opus"}


class FakeTranscriber:
    async def transcribe(self, audio: bytes, content_type: str) -> str:
        if audio == b"broken":
            raise TranscriberUnavailableError
        return f"{len(audio)} bytes of {content_type}"


def client_with(transcriber: Transcriber | None) -> TestClient:
    settings = Settings(database_url="postgresql+asyncpg://unused", speech_provider="none")
    return TestClient(create_app(settings, ScriptedReader({}), transcriber))


@pytest.fixture
def client() -> Iterator[TestClient]:
    with client_with(FakeTranscriber()) as client:
        yield client


def test_returns_the_text(client: TestClient) -> None:
    assert client.get("/api/speech").json() == {"available": True}
    response = client.post("/api/speech", content=b"sound", headers=WEBM)
    assert response.json() == {"text": "5 bytes of audio/webm"}


@pytest.mark.parametrize(
    ("audio", "status"), [(b"", 422), (b"x" * (MAX_AUDIO_BYTES + 1), 413), (b"broken", 503)]
)
def test_refuses_what_it_cannot_use(client: TestClient, audio: bytes, status: int) -> None:
    assert client.post("/api/speech", content=audio, headers=WEBM).status_code == status


def test_says_when_speech_is_not_set_up() -> None:
    with client_with(None) as client:
        assert client.get("/api/speech").json() == {"available": False}
        assert client.post("/api/speech", content=b"x", headers=WEBM).status_code == 503

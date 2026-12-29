import httpx2
import pytest
from openai import AsyncOpenAI

from app.application.transcriber import TranscriberUnavailableError
from app.config.providers import load_providers
from app.infrastructure.ai.factory import create_transcriber
from app.infrastructure.ai.speech import OpenAICompatibleTranscriber


def transcriber(response: httpx2.Response, sent: list[bytes]) -> OpenAICompatibleTranscriber:
    def answer(request: httpx2.Request) -> httpx2.Response:
        sent.append(request.read())
        return response

    http_client = httpx2.AsyncClient(transport=httpx2.MockTransport(answer))
    client = AsyncOpenAI(
        api_key="test", base_url="http://ai.test/v1", http_client=http_client, max_retries=0
    )
    return OpenAICompatibleTranscriber(client, "some-model")


async def test_sends_the_recording_and_returns_the_text() -> None:
    sent: list[bytes] = []
    speech = transcriber(httpx2.Response(200, json={"text": " A four. "}), sent)
    assert await speech.transcribe(b"sound", "audio/webm") == "A four."
    assert b"sound" in sent[0]
    assert b"speech.webm" in sent[0]
    assert b"some-model" in sent[0]


async def test_a_service_error_counts_as_unavailable() -> None:
    speech = transcriber(httpx2.Response(429, json={}), [])
    with pytest.raises(TranscriberUnavailableError):
        await speech.transcribe(b"sound", "audio/webm")


async def test_an_unknown_format_is_not_sent() -> None:
    sent: list[bytes] = []
    with pytest.raises(TranscriberUnavailableError):
        await transcriber(httpx2.Response(200), sent).transcribe(b"sound", "text/plain")
    assert sent == []


@pytest.mark.parametrize(
    ("name", "environment", "is_set_up"),
    [
        ("groq", {"GROQ_API_KEY": "x"}, True),
        ("groq", {}, False),
        ("gemini", {"GEMINI_API_KEY": "x"}, False),
        ("", {}, False),
    ],
)
def test_speech_is_optional(name: str, environment: dict[str, str], is_set_up: bool) -> None:
    created = create_transcriber(name, load_providers(), environment, timeout_seconds=1)
    assert (created is not None) is is_set_up

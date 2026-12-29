"""Runs the real client libraries against a fake network, so no key is needed."""

import json
from collections.abc import Callable
from typing import Any
from uuid import uuid4

import httpx2
import pytest
from anthropic import AsyncAnthropic
from openai import AsyncOpenAI

from app.application.reader import ReaderUnavailableError, ReadingRequest, ReplyReader
from app.domain.models import CheckIn, Question
from app.domain.understanding import Finding, Outcome, SleepWindow
from app.infrastructure.ai.claude import ClaudeReader
from app.infrastructure.ai.openai_compatible import OpenAICompatibleReader

type Respond = Callable[[str], httpx2.Response]

READING = json.dumps(
    {
        "findings": [
            {
                "question_key": "sleep_hours",
                "quote": "11 to 6:30",
                "outcome": "answered",
                "number": None,
                "asleep_at": "23:00",
                "awake_at": "06:30",
                "minutes_awake": None,
            }
        ],
        "possible_emergency": False,
        "medical_questions": ["Is that enough?"],
        "summary_response": "unclear",
    }
)


def openai_response(content: str) -> httpx2.Response:
    message = {"role": "assistant", "content": content}
    choice = {"index": 0, "finish_reason": "stop", "message": message}
    body = {"id": "1", "object": "chat.completion", "created": 0, "model": "m"}
    return httpx2.Response(200, json={**body, "choices": [choice]})


def claude_response(content: str) -> httpx2.Response:
    body = {"id": "1", "type": "message", "role": "assistant", "model": "m"}
    usage = {"input_tokens": 1, "output_tokens": 1}
    ending = {"stop_reason": "end_turn", "stop_sequence": None, "usage": usage}
    text = [{"type": "text", "text": content}]
    return httpx2.Response(200, json={**body, "content": text, **ending})


class Network:
    """Answers every request the same way and keeps what was sent."""

    def __init__(self, response: httpx2.Response) -> None:
        self._response = response
        self.sent: dict[str, Any] = {}

    def client(self) -> httpx2.AsyncClient:
        return httpx2.AsyncClient(transport=httpx2.MockTransport(self._answer))

    def _answer(self, request: httpx2.Request) -> httpx2.Response:
        self.sent = json.loads(request.content)
        return self._response


def openai_reader(network: Network) -> ReplyReader:
    client = AsyncOpenAI(
        api_key="test", base_url="http://ai.test/v1", http_client=network.client(), max_retries=0
    )
    return OpenAICompatibleReader(client, "some-model", {"temperature": 0})


def claude_reader(network: Network) -> ReplyReader:
    client = AsyncAnthropic(api_key="test", http_client=network.client(), max_retries=0)
    return ClaudeReader(client, "some-model", {})


@pytest.fixture
def request_(questions: tuple[Question, ...]) -> ReadingRequest:
    return ReadingRequest("From 11 to 6:30.", questions, CheckIn(uuid4()), questions[2])


both_kinds = pytest.mark.parametrize(
    ("create", "respond"), [(openai_reader, openai_response), (claude_reader, claude_response)]
)


@both_kinds
async def test_translates_the_reading(
    create: Callable[[Network], ReplyReader], respond: Respond, request_: ReadingRequest
) -> None:
    network = Network(respond(READING))
    understanding = await create(network).read(request_)

    window = SleepWindow("23:00", "06:30", 0)
    expected = Finding("sleep_hours", Outcome.ANSWERED, "11 to 6:30", sleep_window=window)
    assert understanding.findings == (expected,)
    assert understanding.medical_questions == ("Is that enough?",)
    assert not understanding.possible_emergency
    assert network.sent["model"] == "some-model"
    assert "From 11 to 6:30." in json.dumps(network.sent["messages"])


@both_kinds
@pytest.mark.parametrize("content", ["not json", "{}", '{"findings": "none"}'])
async def test_a_malformed_reading_counts_as_unavailable(
    create: Callable[[Network], ReplyReader],
    respond: Respond,
    request_: ReadingRequest,
    content: str,
) -> None:
    with pytest.raises(ReaderUnavailableError):
        await create(Network(respond(content))).read(request_)


@pytest.mark.parametrize("create", [openai_reader, claude_reader])
@pytest.mark.parametrize("status", [401, 429, 500])
async def test_a_service_error_counts_as_unavailable(
    create: Callable[[Network], ReplyReader], request_: ReadingRequest, status: int
) -> None:
    network = Network(httpx2.Response(status, json={"error": {"message": "no"}}))
    with pytest.raises(ReaderUnavailableError):
        await create(network).read(request_)


async def test_schema_is_strict_so_providers_must_follow_it(request_: ReadingRequest) -> None:
    network = Network(openai_response(READING))
    await openai_reader(network).read(request_)

    schema = network.sent["response_format"]["json_schema"]
    finding = schema["schema"]["$defs"]["AiFinding"]
    assert schema["strict"] is True
    assert finding["additionalProperties"] is False
    assert set(finding["required"]) == set(finding["properties"])

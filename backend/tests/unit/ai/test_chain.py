import asyncio
import logging
from uuid import uuid4

import pytest

from app.application.reader import ReaderUnavailableError, ReadingRequest
from app.domain.models import CheckIn
from app.domain.understanding import ReplyUnderstanding
from app.infrastructure.ai.chain import ReaderChain

REQUEST = ReadingRequest("My private words", (), CheckIn(uuid4()), None)
ANSWER = ReplyUnderstanding()


class Working:
    def __init__(self) -> None:
        self.calls = 0
        self.running = 0
        self.most_at_once = 0

    async def read(self, request: ReadingRequest) -> ReplyUnderstanding:
        self.calls += 1
        self.running += 1
        self.most_at_once = max(self.most_at_once, self.running)
        await asyncio.sleep(0)
        self.running -= 1
        return ANSWER


class Failing:
    async def read(self, request: ReadingRequest) -> ReplyUnderstanding:
        raise ReaderUnavailableError("quota used up")


class FailingOnce:
    """Like a free service that is busy for a moment."""

    def __init__(self) -> None:
        self.calls = 0

    async def read(self, request: ReadingRequest) -> ReplyUnderstanding:
        self.calls += 1
        if self.calls == 1:
            raise ReaderUnavailableError("busy")
        return ANSWER


async def test_tries_again_after_a_short_failure() -> None:
    chain = ReaderChain([("a", FailingOnce())], 5, pause_seconds=0)
    assert await chain.read(REQUEST) is ANSWER


async def test_uses_only_the_first_when_it_works() -> None:
    first, second = Working(), Working()
    assert await ReaderChain([("a", first), ("b", second)], 5).read(REQUEST) is ANSWER
    assert (first.calls, second.calls) == (1, 0)


async def test_falls_back_without_logging_the_patients_words(
    caplog: pytest.LogCaptureFixture,
) -> None:
    with caplog.at_level(logging.WARNING):
        result = await ReaderChain([("a", Failing()), ("b", Working())], 5).read(REQUEST)
    assert result is ANSWER
    assert "quota used up" in caplog.text
    assert "private words" not in caplog.text


async def test_reports_when_every_provider_fails() -> None:
    with pytest.raises(ReaderUnavailableError):
        await ReaderChain([("a", Failing()), ("b", Failing())], 5, pause_seconds=0).read(REQUEST)


async def test_limits_requests_at_the_same_time() -> None:
    reader = Working()
    chain = ReaderChain([("a", reader)], max_concurrent=2)
    await asyncio.gather(*(chain.read(REQUEST) for _ in range(6)))
    assert reader.most_at_once == 2


def test_needs_a_provider() -> None:
    with pytest.raises(ValueError):
        ReaderChain([], 5)

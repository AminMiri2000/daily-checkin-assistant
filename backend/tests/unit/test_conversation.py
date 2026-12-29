from uuid import uuid4

import pytest

from app.application.conversation import handle_reply
from app.application.reader import ReaderUnavailableError, ReadingRequest
from app.domain import flow
from app.domain.flow import PromptKind
from app.domain.models import CheckIn, CheckInStatus, Question
from app.domain.understanding import (
    Finding,
    Outcome,
    ReplyUnderstanding,
    SummaryResponse,
)


class FakeReader:
    """Gives a prepared answer and remembers what it was asked."""

    def __init__(self, answer: ReplyUnderstanding | None = None) -> None:
        self._answer = answer
        self.requests: list[ReadingRequest] = []

    async def read(self, request: ReadingRequest) -> ReplyUnderstanding:
        self.requests.append(request)
        if self._answer is None:
            raise ReaderUnavailableError
        return self._answer


async def test_emergency_phrase_never_reaches_the_ai(questions: tuple[Question, ...]) -> None:
    reader = FakeReader()
    check_in = flow.start(uuid4(), questions).check_in
    step = await handle_reply(check_in, questions, "I have chest pain", reader)
    assert step.check_in.status is CheckInStatus.STOPPED_EMERGENCY
    assert reader.requests == []


async def test_tells_the_ai_which_question_was_asked(questions: tuple[Question, ...]) -> None:
    reader = FakeReader(ReplyUnderstanding((Finding("mood", Outcome.ANSWERED, "Good", 4),)))
    check_in = flow.start(uuid4(), questions).check_in
    step = await handle_reply(check_in, questions, "Good", reader)
    assert reader.requests[0].current == questions[0]
    assert step.prompts[-1].question_key == "pain"


async def test_summary_reply_is_read_without_a_question(questions: tuple[Question, ...]) -> None:
    reader = FakeReader(ReplyUnderstanding(summary_response=SummaryResponse.AGREES))
    check_in = CheckIn(uuid4(), CheckInStatus.AWAITING_CONFIRMATION)
    step = await handle_reply(check_in, (), "Yes", reader)
    assert reader.requests[0].current is None
    assert step.prompts[-1].kind is PromptKind.FINISHED


async def test_a_possible_emergency_stops_the_chat_when_the_ai_is_down(
    questions: tuple[Question, ...],
) -> None:
    check_in = flow.start(uuid4(), questions).check_in
    step = await handle_reply(check_in, questions, "My chest feels tight", FakeReader())
    assert step.check_in.status is CheckInStatus.STOPPED_EMERGENCY


async def test_a_working_ai_decides_about_warning_signs(questions: tuple[Question, ...]) -> None:
    """The broad backup list must not overrule an AI that understood the reply."""
    reader = FakeReader(ReplyUnderstanding((Finding("mood", Outcome.ANSWERED, "Good", 4),)))
    check_in = flow.start(uuid4(), questions).check_in
    step = await handle_reply(check_in, questions, "Good, no blood today", reader)
    assert step.check_in.status is CheckInStatus.IN_PROGRESS


async def test_ai_failure_is_passed_on(questions: tuple[Question, ...]) -> None:
    check_in = flow.start(uuid4(), questions).check_in
    with pytest.raises(ReaderUnavailableError):
        await handle_reply(check_in, questions, "Good", FakeReader())

"""The shapes of requests and responses."""

from collections.abc import Sequence
from typing import Annotated, Self
from uuid import UUID

from pydantic import BaseModel, StringConstraints

from app.application.messages import Author
from app.application.service import ReplyMode
from app.application.store import StoredCheckIn
from app.domain.flow import current_question
from app.domain.models import CheckInStatus, Question, QuestionKind
from app.domain.record import RecordValue, build_record

MAX_REPLY_LENGTH = 1000


class StartRequest(BaseModel):
    # A random ID the page keeps, so the next check-in can follow up on this one.
    patient_id: UUID | None = None


class ReplyRequest(BaseModel):
    # Made by the page, so sending the same reply again is harmless.
    id: UUID
    text: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=MAX_REPLY_LENGTH)
    ]
    mode: ReplyMode = ReplyMode.WRITTEN
    # Set when the patient changes one answer at the summary.
    change_key: str | None = None


class MessageResponse(BaseModel):
    id: UUID
    author: Author
    kind: str
    text: str


class ChoiceResponse(BaseModel):
    value: int
    label: str


class QuestionResponse(BaseModel):
    key: str
    kind: QuestionKind
    label: str
    choices: list[ChoiceResponse]  # buttons for scale questions, otherwise empty


class AnswerResponse(BaseModel):
    """One line of the summary, with the words it is based on."""

    question: QuestionResponse
    value: RecordValue
    value_label: str | None
    quote: str | None
    previous: RecordValue  # from the last confirmed check-in, for comparison
    previous_label: str | None


class CheckInResponse(BaseModel):
    id: UUID
    status: CheckInStatus
    messages: list[MessageResponse]
    current_question: QuestionResponse | None
    answers: list[AnswerResponse]
    care_team_questions: list[str]
    record: dict[str, RecordValue]

    @classmethod
    def build(cls, stored: StoredCheckIn, questions: Sequence[Question]) -> Self:
        check_in = stored.check_in
        record = build_record(check_in, questions)
        in_progress = check_in.status is CheckInStatus.IN_PROGRESS
        current = current_question(check_in, questions) if in_progress else None
        return cls(
            id=check_in.id,
            status=check_in.status,
            messages=[
                MessageResponse(id=m.id, author=m.author, kind=m.kind, text=m.text)
                for m in stored.messages
            ],
            current_question=_question(current) if current else None,
            answers=[_answer(stored, question, record[question.key]) for question in questions],
            care_team_questions=list(check_in.care_team_questions),
            record=record,
        )


def _question(question: Question) -> QuestionResponse:
    choices = []
    if question.kind is QuestionKind.SCALE:
        assert question.minimum is not None and question.maximum is not None  # noqa: S101
        choices = [
            ChoiceResponse(value=value, label=question.labels.get(value, str(value)))
            for value in range(int(question.minimum), int(question.maximum) + 1)
        ]
    return QuestionResponse(
        key=question.key, kind=question.kind, label=question.label, choices=choices
    )


def _answer(stored: StoredCheckIn, question: Question, value: RecordValue) -> AnswerResponse:
    answer = stored.check_in.answers.get(question.key)
    previous = stored.check_in.previous.get(question.key)
    return AnswerResponse(
        question=_question(question),
        value=value,
        value_label=_label(question, value),
        quote=answer.quote if answer else None,
        previous=previous,
        previous_label=_label(question, previous),
    )


def _label(question: Question, value: RecordValue) -> str | None:
    return question.labels.get(int(value)) if isinstance(value, int | float) else None

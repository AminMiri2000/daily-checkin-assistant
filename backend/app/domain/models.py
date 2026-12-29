"""The vocabulary of a check-in. Plain, immutable data with no outside dependencies."""

from collections.abc import Mapping
from dataclasses import dataclass, field
from enum import StrEnum
from types import MappingProxyType
from uuid import UUID


class QuestionKind(StrEnum):
    """How an answer is checked and stored."""

    SCALE = "scale"  # whole number, such as mood or pain
    HOURS = "hours"  # number that may have decimals, such as sleep
    TEXT = "text"  # the patient's own words, such as symptoms


@dataclass(frozen=True, slots=True)
class Question:
    """One topic the chat asks about. Loaded from ``questions.yaml``."""

    key: str
    kind: QuestionKind
    label: str
    ask: str
    ask_again: str
    ai_hint: str
    minimum: float | None = None
    maximum: float | None = None
    # Names for scale values, such as 1 for "Very low". May be empty.
    labels: Mapping[int, str] = field(default_factory=dict)


class AnswerState(StrEnum):
    """What we know about one question."""

    ANSWERED = "answered"
    # The patient mentioned something before we asked. We keep it, but still ask.
    MENTIONED_EARLY = "mentioned_early"
    DECLINED = "declined"
    UNCLEAR = "unclear"  # still unclear after asking again, so left empty


@dataclass(frozen=True, slots=True)
class Answer:
    """A checked answer, with the patient's words that support it."""

    state: AnswerState
    value: float | str | None = None
    quote: str | None = None

    @property
    def is_settled(self) -> bool:
        """Whether the chat can move past this question."""
        return self.state is not AnswerState.MENTIONED_EARLY


class CheckInStatus(StrEnum):
    IN_PROGRESS = "in_progress"
    AWAITING_CONFIRMATION = "awaiting_confirmation"
    CONFIRMED = "confirmed"
    STOPPED_EMERGENCY = "stopped_emergency"


def _no_answers() -> Mapping[str, Answer]:
    return MappingProxyType({})


@dataclass(frozen=True, slots=True)
class CheckIn:
    """The full state of one conversation.

    It is immutable: every rule returns a new copy. Any API server can therefore
    load it, apply one reply and save it, without sharing memory with the others.
    """

    id: UUID
    status: CheckInStatus = CheckInStatus.IN_PROGRESS
    answers: Mapping[str, Answer] = field(default_factory=_no_answers)
    asked_again: frozenset[str] = frozenset()
    # Medical questions the patient asked. The chat never answers them, but keeps them.
    care_team_questions: tuple[str, ...] = ()

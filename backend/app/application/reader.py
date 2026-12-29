"""What the application needs from an AI, without saying which AI it is."""

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Protocol

from app.domain.models import CheckIn, Question
from app.domain.understanding import ReplyUnderstanding


@dataclass(frozen=True, slots=True)
class ReadingRequest:
    """One reply, with the little context needed to understand it."""

    reply: str
    questions: Sequence[Question]
    check_in: CheckIn
    # The question the patient is answering, or None when replying to the summary.
    current: Question | None


class ReplyReader(Protocol):
    """Anything that can read a patient's reply: Gemini, Claude, a test double."""

    async def read(self, request: ReadingRequest) -> ReplyUnderstanding: ...


class ReaderUnavailableError(Exception):
    """The AI did not give a usable answer. The chat offers buttons instead."""

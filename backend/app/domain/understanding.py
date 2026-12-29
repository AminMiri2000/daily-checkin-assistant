"""What the AI reports about one reply.

This is a claim, not a fact. ``validation.py`` checks every finding before any of
it reaches the record.
"""

from dataclasses import dataclass
from enum import StrEnum


class Outcome(StrEnum):
    ANSWERED = "answered"
    NOTHING_TO_REPORT = "nothing_to_report"  # for example, "no symptoms"
    DECLINED = "declined"
    UNCLEAR = "unclear"


class SummaryResponse(StrEnum):
    """How the patient reacted to "Is this summary right?"."""

    AGREES = "agrees"
    CORRECTS = "corrects"
    UNCLEAR = "unclear"


@dataclass(frozen=True, slots=True)
class SleepWindow:
    """Clock times the patient gave. Code does the arithmetic, not the AI."""

    asleep_at: str  # 24-hour "HH:MM"
    awake_at: str  # 24-hour "HH:MM"
    minutes_awake: int = 0


@dataclass(frozen=True, slots=True)
class Finding:
    """What the AI thinks a reply says about one question."""

    question_key: str
    outcome: Outcome
    quote: str = ""  # copied from the reply, so we can check it is really there
    number: float | None = None
    sleep_window: SleepWindow | None = None


@dataclass(frozen=True, slots=True)
class ReplyUnderstanding:
    """Everything the AI found in one reply."""

    findings: tuple[Finding, ...] = ()
    possible_emergency: bool = False
    # Questions about causes, treatment or medicine, copied from the reply.
    medical_questions: tuple[str, ...] = ()
    summary_response: SummaryResponse = SummaryResponse.UNCLEAR

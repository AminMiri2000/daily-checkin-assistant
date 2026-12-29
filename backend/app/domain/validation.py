"""Checks on the AI's findings. A finding that fails any check is thrown away."""

import math

from app.domain.models import Answer, AnswerState, Question, QuestionKind
from app.domain.sleep import hours_asleep
from app.domain.text import find_quote
from app.domain.understanding import Finding, Outcome


def validate_finding(finding: Finding, question: Question, reply: str) -> Answer | None:
    """Turn a finding into an answer, or return None if it cannot be trusted."""
    if finding.outcome is Outcome.UNCLEAR:
        return None

    # Every claim must point to words the patient really typed.
    quote = find_quote(finding.quote, reply)
    if quote is None:
        return None

    if finding.outcome is Outcome.DECLINED:
        return Answer(AnswerState.DECLINED, quote=quote)
    if question.kind is QuestionKind.TEXT:
        value = None if finding.outcome is Outcome.NOTHING_TO_REPORT else quote
        return Answer(AnswerState.ANSWERED, value=value, quote=quote)
    if finding.outcome is Outcome.NOTHING_TO_REPORT:
        return None  # "nothing" is not a number, so the chat should ask again

    number = _number_from(finding, question)
    if number is None or not _is_allowed(number, question):
        return None
    return Answer(AnswerState.ANSWERED, value=number, quote=quote)


def _number_from(finding: Finding, question: Question) -> float | None:
    """Prefer clock times for sleep, because code can work those out exactly."""
    window = finding.sleep_window
    if question.kind is not QuestionKind.HOURS or window is None:
        return finding.number
    try:
        return hours_asleep(window.asleep_at, window.awake_at, window.minutes_awake)
    except ValueError:
        return None


def _is_allowed(number: float, question: Question) -> bool:
    if not math.isfinite(number):
        return False
    if question.kind is QuestionKind.SCALE and not float(number).is_integer():
        return False
    if question.minimum is not None and number < question.minimum:
        return False
    return question.maximum is None or number <= question.maximum

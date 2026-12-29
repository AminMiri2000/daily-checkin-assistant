"""The conversation rules: what happens after each reply.

Every function is pure. It takes a check-in and returns a new one, plus the
messages the chat should show next. Nothing here knows about the web, the
database or the AI.
"""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, replace
from enum import StrEnum
from types import MappingProxyType
from uuid import UUID

from app.domain.models import Answer, AnswerState, CheckIn, CheckInStatus, Question, QuestionKind
from app.domain.text import find_quote
from app.domain.understanding import ReplyUnderstanding, SummaryResponse
from app.domain.validation import validate_finding


class PromptKind(StrEnum):
    """What the chat should say next. The wording lives elsewhere, as fixed text."""

    ASK = "ask"
    ASK_AGAIN = "ask_again"
    MEDICAL_ADVICE = "medical_advice"
    SUMMARY = "summary"
    CORRECTION_HELP = "correction_help"
    EMERGENCY = "emergency"
    FINISHED = "finished"


@dataclass(frozen=True, slots=True)
class Prompt:
    kind: PromptKind
    question_key: str | None = None


@dataclass(frozen=True, slots=True)
class Step:
    """The result of one move in the conversation."""

    check_in: CheckIn
    prompts: tuple[Prompt, ...]


class InvalidMoveError(Exception):
    """Raised when a move does not fit the state of the check-in."""


def start(
    check_in_id: UUID, questions: Sequence[Question], last_time: CheckIn | None = None
) -> Step:
    """Begin a check-in with the first question. ``last_time`` is an earlier check-in."""
    if not questions:
        raise ValueError("A check-in needs at least one question")
    previous = {
        key: answer.value
        for key, answer in (last_time.answers.items() if last_time else ())
        if answer.value is not None
    }
    return _ask_next(CheckIn(id=check_in_id, previous=MappingProxyType(previous)), questions)


def current_question(check_in: CheckIn, questions: Sequence[Question]) -> Question | None:
    """Return the first question that is not settled, or None if all are."""
    for question in questions:
        answer = check_in.answers.get(question.key)
        if answer is None or not answer.is_settled:
            return question
    return None


def require_open(check_in: CheckIn) -> None:
    """Raise InvalidMoveError if the check-in is finished or stopped."""
    _require(check_in, CheckInStatus.IN_PROGRESS, CheckInStatus.AWAITING_CONFIRMATION)


def stop_for_emergency(check_in: CheckIn) -> Step:
    """Lock the check-in. Answers given so far are kept, but never confirmed."""
    require_open(check_in)
    stopped = replace(check_in, status=CheckInStatus.STOPPED_EMERGENCY)
    return Step(stopped, (Prompt(PromptKind.EMERGENCY),))


def apply_reply(
    check_in: CheckIn,
    questions: Sequence[Question],
    reply: str,
    understanding: ReplyUnderstanding,
) -> Step:
    """Record what a reply says, then ask again, move on or show the summary."""
    _require(check_in, CheckInStatus.IN_PROGRESS)
    if understanding.possible_emergency:
        return stop_for_emergency(check_in)

    question = current_question(check_in, questions)
    if question is None:
        raise InvalidMoveError("There is no question left to answer")

    found = _valid_answers(questions, reply, understanding)
    updated = _keep_medical_questions(check_in, reply, understanding)
    updated = _record(updated, questions, question, found)
    advice = _advice_prompt(understanding)

    if question.key in found:
        return _with_first(advice, _ask_next(updated, questions))

    if question.key not in check_in.asked_again:
        updated = replace(updated, asked_again=updated.asked_again | {question.key})
        return Step(updated, (*advice, Prompt(PromptKind.ASK_AGAIN, question.key)))

    # Asked twice without a clear answer. Leave it empty rather than guess.
    early = check_in.answers.get(question.key)
    given_up = _settle_early(early) if early else Answer(AnswerState.UNCLEAR)
    updated = _with_answers(updated, {question.key: given_up})
    return _with_first(advice, _ask_next(updated, questions))


def apply_summary_reply(
    check_in: CheckIn,
    questions: Sequence[Question],
    reply: str,
    understanding: ReplyUnderstanding,
) -> Step:
    """Handle the reply to "Is this summary right?"."""
    _require(check_in, CheckInStatus.AWAITING_CONFIRMATION)
    if understanding.possible_emergency:
        return stop_for_emergency(check_in)

    check_in = _keep_medical_questions(check_in, reply, understanding)
    advice = _advice_prompt(understanding)
    valid = _valid_answers(questions, reply, understanding)
    changes = {key: new for key, new in valid.items() if _changes_value(check_in, key, new)}
    if changes:
        # Also covers "Yes, but my pain is 5": a correction always beats a yes, and
        # the patient sees the new summary before anything is confirmed.
        updated = _with_answers(check_in, changes)
        return Step(updated, (*advice, Prompt(PromptKind.SUMMARY)))

    # A finding that failed a check may be a correction we did not understand, so
    # the chat must not treat the reply as a plain yes.
    all_understood = len(valid) == len({f.question_key for f in understanding.findings})
    if understanding.summary_response is SummaryResponse.AGREES and all_understood:
        return _with_first(advice, confirm(check_in))
    if understanding.findings and all_understood:
        return Step(check_in, (*advice, Prompt(PromptKind.SUMMARY)))  # changed to the same value
    return Step(check_in, (*advice, Prompt(PromptKind.CORRECTION_HELP)))


def confirm(check_in: CheckIn) -> Step:
    """Finish the check-in once the patient agrees with the summary."""
    _require(check_in, CheckInStatus.AWAITING_CONFIRMATION)
    confirmed = replace(check_in, status=CheckInStatus.CONFIRMED)
    return Step(confirmed, (Prompt(PromptKind.FINISHED),))


def _require(check_in: CheckIn, *allowed: CheckInStatus) -> None:
    if check_in.status not in allowed:
        raise InvalidMoveError(f"Not possible while the check-in is {check_in.status}")


def _valid_answers(
    questions: Sequence[Question], reply: str, understanding: ReplyUnderstanding
) -> dict[str, Answer]:
    """Keep only findings that pass every check.

    If a question has several, the last number wins, but symptoms are added together.
    """
    by_key = {question.key: question for question in questions}
    answers: dict[str, Answer] = {}
    for finding in understanding.findings:
        question = by_key.get(finding.question_key)
        if question is None:
            continue
        answer = validate_finding(finding, question, reply)
        if answer is None:
            continue
        if question.kind is QuestionKind.TEXT:
            answer = _merge_text(answers.get(question.key), answer)
        answers[question.key] = answer
    return answers


def _record(
    check_in: CheckIn,
    questions: Sequence[Question],
    current: Question,
    found: Mapping[str, Answer],
) -> CheckIn:
    """Save the answer to the current question, and useful extras given with it."""
    changes: dict[str, Answer] = {}
    for question in questions:
        answer = found.get(question.key)
        if answer is None:
            continue
        previous = check_in.answers.get(question.key)
        if question.kind is QuestionKind.TEXT:
            answer = _merge_text(previous, answer)
        if question.key == current.key:
            changes[question.key] = answer
        elif answer.value is not None:
            changes[question.key] = _as_extra(question, previous, answer)
    return _with_answers(check_in, changes)


def _as_extra(question: Question, previous: Answer | None, answer: Answer) -> Answer:
    """Decide how to keep an answer to a question the chat was not asking.

    A number is complete, so its question can be skipped. Words may not be the whole
    story, so the chat keeps them and still asks, unless it has asked already.
    """
    already_asked = previous is not None and previous.is_settled
    if question.kind is QuestionKind.TEXT and not already_asked:
        return replace(answer, state=AnswerState.MENTIONED_EARLY)
    return answer


def _merge_text(previous: Answer | None, new: Answer) -> Answer:
    """Add new words to earlier ones, so a symptom mentioned early is never lost."""
    if previous is None or not isinstance(previous.value, str):
        return new
    if not isinstance(new.value, str) or new.value.casefold() in previous.value.casefold():
        return _settle_early(previous)
    joined = f"{previous.value}; {new.value}"
    return Answer(AnswerState.ANSWERED, value=joined, quote=joined)


def _settle_early(answer: Answer) -> Answer:
    return replace(answer, state=AnswerState.ANSWERED)


def _with_answers(check_in: CheckIn, changes: Mapping[str, Answer]) -> CheckIn:
    return replace(check_in, answers=MappingProxyType({**check_in.answers, **changes}))


def _ask_next(check_in: CheckIn, questions: Sequence[Question]) -> Step:
    question = current_question(check_in, questions)
    if question is not None:
        return Step(check_in, (Prompt(PromptKind.ASK, question.key),))
    waiting = replace(check_in, status=CheckInStatus.AWAITING_CONFIRMATION)
    return Step(waiting, (Prompt(PromptKind.SUMMARY),))


def _changes_value(check_in: CheckIn, key: str, new: Answer) -> bool:
    previous = check_in.answers.get(key)
    return previous is None or previous.value != new.value


def _keep_medical_questions(
    check_in: CheckIn, reply: str, understanding: ReplyUnderstanding
) -> CheckIn:
    """Save new medical questions in the patient's own words.

    If the AI did not copy a question exactly, the whole reply is kept, so it is not lost.
    """
    kept = list(check_in.care_team_questions)
    for question in understanding.medical_questions:
        words = find_quote(question, reply) or reply
        if words not in kept:
            kept.append(words)
    return replace(check_in, care_team_questions=tuple(kept))


def _advice_prompt(understanding: ReplyUnderstanding) -> tuple[Prompt, ...]:
    if understanding.medical_questions:
        return (Prompt(PromptKind.MEDICAL_ADVICE),)
    return ()


def _with_first(prompts: tuple[Prompt, ...], step: Step) -> Step:
    return replace(step, prompts=(*prompts, *step.prompts))

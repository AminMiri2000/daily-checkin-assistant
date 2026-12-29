"""Plays the test cases through the real conversation code and compares the results."""

from collections.abc import Sequence
from dataclasses import dataclass
from uuid import uuid4

from app.application.conversation import handle_reply
from app.application.reader import ReaderUnavailableError, ReplyReader
from app.domain import flow
from app.domain.flow import PromptKind, Step
from app.domain.models import Answer, AnswerState, CheckIn, CheckInStatus, Question
from app.domain.record import RecordValue, build_record
from app.domain.text import normalize
from evaluation.cases import Expected, NewReply, Patient

_MAX_TURNS = 20  # more than any check-in needs, so a loop cannot run forever


@dataclass(frozen=True, slots=True)
class Check:
    """One compared value."""

    case: str
    field: str
    expected: str
    actual: str
    passed: bool


async def check_patient(
    patient: Patient, questions: Sequence[Question], reader: ReplyReader
) -> list[Check]:
    """Play a full conversation, then compare every field of the record."""
    try:
        check_in = await _play(patient, questions, reader)
    except ReaderUnavailableError as error:
        return [Check(patient.id, "all", "a finished check-in", f"AI failed: {error}", False)]

    record = build_record(check_in, questions)
    checks = [
        _compare(patient.id, key, expected, record[key]) for key, expected in patient.record.items()
    ]
    asked = [normalize(question).rstrip("?") for question in patient.questions]
    kept = [normalize(question).rstrip("?") for question in check_in.care_team_questions]
    checks.append(
        Check(patient.id, "questions", _list(asked), _list(kept), sorted(asked) == sorted(kept))
    )
    ending = CheckInStatus.STOPPED_EMERGENCY if patient.stops else CheckInStatus.CONFIRMED
    checks.append(Check(patient.id, "ending", ending, check_in.status, check_in.status is ending))
    return checks


async def check_new_reply(
    case: NewReply, questions: Sequence[Question], reader: ReplyReader
) -> Check:
    """Send one reply to the question it answers, and compare what the chat does."""
    questions = _with_first(case.asked, questions)
    check_in = flow.start(uuid4(), questions, _last_check_in(case)).check_in
    try:
        step = await handle_reply(check_in, questions, case.reply, reader)
    except ReaderUnavailableError as error:
        return Check(case.reply, case.asked, _describe(case), f"AI failed: {error}", False)

    stopped = step.check_in.status is CheckInStatus.STOPPED_EMERGENCY
    if case.emergency or stopped:
        actual = "stop" if stopped else "no stop"
        return Check(case.reply, "emergency", _describe(case), actual, case.emergency and stopped)

    actual, passed = _outcome(case, step)
    advice = PromptKind.MEDICAL_ADVICE in {prompt.kind for prompt in step.prompts}
    if advice is not case.advice:
        actual, passed = f"{actual}, medical question {'seen' if advice else 'missed'}", False
    return Check(case.reply, case.asked, _describe(case), actual, passed)


async def _play(patient: Patient, questions: Sequence[Question], reader: ReplyReader) -> CheckIn:
    step = flow.start(uuid4(), questions)
    corrected = False
    for _ in range(_MAX_TURNS):
        prompt = step.prompts[-1]
        if prompt.kind in (PromptKind.EMERGENCY, PromptKind.FINISHED, PromptKind.CORRECTION_HELP):
            break
        if prompt.kind is PromptKind.SUMMARY:
            # The brief gives one reply to the summary. After a correction, the patient
            # sees the new summary and agrees.
            reply = "Yes." if corrected else _reply_for(patient, "summary", again=False)
            corrected = True
        else:
            again = prompt.kind is PromptKind.ASK_AGAIN
            reply = _reply_for(patient, prompt.question_key or "", again=again)
        step = await handle_reply(step.check_in, questions, reply, reader)
    return step.check_in


def _reply_for(patient: Patient, topic: str, *, again: bool) -> str:
    reply = patient.replies.get(topic)
    if reply is None:
        return "Yes."  # only reached if a chat that should have stopped goes on
    return reply.again if again and reply.again else reply.first


def _with_first(key: str, questions: Sequence[Question]) -> list[Question]:
    """Put one question first, so the chat is waiting for exactly that answer."""
    return sorted(questions, key=lambda question: question.key != key)


def _outcome(case: NewReply, step: Step) -> tuple[str, bool]:
    answer = step.check_in.answers.get(case.asked)
    if answer is None:
        return "again", case.expect == "again"
    if answer.state is AnswerState.DECLINED:
        return "declined", case.expect == "declined"
    if answer.value is None:
        return "none", case.expect == "none"
    return str(answer.value), _matches(case.expect, answer.value)


def _compare(case: str, field: str, expected: Expected, actual: RecordValue) -> Check:
    return Check(case, field, _show(expected), _show(actual), _matches(expected, actual))


def _matches(expected: Expected, actual: RecordValue) -> bool:
    if isinstance(expected, list):
        return isinstance(actual, str) and normalize(actual).rstrip(".") in map(normalize, expected)
    return expected == actual


def _last_check_in(case: NewReply) -> CheckIn | None:
    if case.last_time is None:
        return None
    answer = Answer(AnswerState.ANSWERED, case.last_time, case.last_time)
    return CheckIn(uuid4(), CheckInStatus.CONFIRMED, {case.asked: answer})


def _list(texts: Sequence[str]) -> str:
    return "; ".join(texts) or "none"


def _describe(case: NewReply) -> str:
    return "stop" if case.emergency else _show(case.expect)


def _show(value: Expected | RecordValue) -> str:
    if value is None:
        return "empty"
    return value[0] if isinstance(value, list) else str(value)

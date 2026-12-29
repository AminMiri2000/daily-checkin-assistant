"""Handles one patient reply from start to finish."""

from collections.abc import Sequence

from app.application.reader import ReaderUnavailableError, ReadingRequest, ReplyReader
from app.domain import flow
from app.domain.flow import Step
from app.domain.models import CheckIn, CheckInStatus, Question
from app.domain.safety import contains_emergency_phrase, contains_warning_sign


async def handle_reply(
    check_in: CheckIn,
    questions: Sequence[Question],
    reply: str,
    reader: ReplyReader,
    change: Question | None = None,
) -> Step:
    """Apply the emergency rule, then let the AI read the reply, then apply the rules.

    ``change`` is the answer the patient chose to change at the summary, if any.
    Raises ReaderUnavailableError if no AI could read it. The check-in is unchanged then.
    """
    flow.require_open(check_in)
    if contains_emergency_phrase(reply):
        return flow.stop_for_emergency(check_in)

    if change is not None and check_in.status is not CheckInStatus.AWAITING_CONFIRMATION:
        raise flow.InvalidMoveError("Answers can only be changed at the summary")
    current = change or flow.current_question(check_in, questions)
    try:
        understanding = await reader.read(ReadingRequest(reply, questions, check_in, current))
    except ReaderUnavailableError:
        # Nobody checked this reply for an emergency in other words, so be careful.
        if contains_warning_sign(reply):
            return flow.stop_for_emergency(check_in)
        raise

    if check_in.status is CheckInStatus.AWAITING_CONFIRMATION:
        return flow.apply_summary_reply(check_in, questions, reply, understanding)
    return flow.apply_reply(check_in, questions, reply, understanding)

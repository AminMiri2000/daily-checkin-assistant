"""Reads buttons and simple fields. It needs no AI, so it always works.

The chat uses it when the patient taps an answer, and when every AI is unavailable.
"""

from app.application.reader import ReadingRequest
from app.domain.models import QuestionKind
from app.domain.safety import contains_warning_sign
from app.domain.understanding import Finding, Outcome, ReplyUnderstanding, SummaryResponse

# What the page sends when the patient taps these buttons.
SKIP = "Skip"
NONE = "None"
YES = "Yes"


class DirectReader:
    async def read(self, request: ReadingRequest) -> ReplyUnderstanding:
        reply, question = request.reply, request.current
        if question is None:
            agrees = reply == YES
            response = SummaryResponse.AGREES if agrees else SummaryResponse.UNCLEAR
            return ReplyUnderstanding(summary_response=response)

        if reply == SKIP:
            finding = Finding(question.key, Outcome.DECLINED, reply)
        elif question.kind is QuestionKind.TEXT:
            outcome = Outcome.NOTHING_TO_REPORT if reply == NONE else Outcome.ANSWERED
            finding = Finding(question.key, outcome, reply)
        else:
            finding = Finding(question.key, Outcome.ANSWERED, reply, number=_to_number(reply))
        # A short answer typed without AI still needs a check for emergencies.
        return ReplyUnderstanding((finding,), possible_emergency=contains_warning_sign(reply))


def _to_number(text: str) -> float | None:
    try:
        return float(text)
    except ValueError:
        return None

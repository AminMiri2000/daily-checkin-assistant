"""The finished record for the care team, in the format the brief asks for."""

from collections.abc import Sequence

from app.domain.models import CheckIn, CheckInStatus, Question, QuestionKind

type RecordValue = int | float | str | None


def build_record(check_in: CheckIn, questions: Sequence[Question]) -> dict[str, RecordValue]:
    """Return one value per question, plus ``confirmed``. None means empty."""
    record: dict[str, RecordValue] = {
        question.key: _value_for(check_in, question) for question in questions
    }
    is_confirmed = check_in.status is CheckInStatus.CONFIRMED
    record["confirmed"] = "Yes" if is_confirmed else None
    return record


def _value_for(check_in: CheckIn, question: Question) -> RecordValue:
    answer = check_in.answers.get(question.key)
    if answer is None:
        return None
    if question.kind is QuestionKind.SCALE and isinstance(answer.value, float | int):
        return int(answer.value)  # the brief asks for whole numbers
    return answer.value

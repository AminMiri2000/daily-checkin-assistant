from uuid import uuid4

import pytest

from app.application.direct_reader import DirectReader
from app.application.reader import ReadingRequest
from app.domain.models import CheckIn, Question
from app.domain.understanding import Finding, Outcome, SummaryResponse


@pytest.mark.parametrize(
    ("key", "reply", "expected"),
    [
        ("pain", "3", Finding("pain", Outcome.ANSWERED, "3", number=3)),
        ("pain", "Skip", Finding("pain", Outcome.DECLINED, "Skip")),
        ("pain", "a lot", Finding("pain", Outcome.ANSWERED, "a lot", number=None)),
        ("symptoms", "None", Finding("symptoms", Outcome.NOTHING_TO_REPORT, "None")),
        ("symptoms", "a cough", Finding("symptoms", Outcome.ANSWERED, "a cough")),
    ],
)
async def test_reads_buttons_and_fields(
    by_key: dict[str, Question], key: str, reply: str, expected: Finding
) -> None:
    request = ReadingRequest(reply, (), CheckIn(uuid4()), by_key[key])
    assert (await DirectReader().read(request)).findings == (expected,)


@pytest.mark.parametrize(
    ("reply", "expected"), [("Yes", SummaryResponse.AGREES), ("No", SummaryResponse.UNCLEAR)]
)
async def test_only_yes_agrees_with_the_summary(reply: str, expected: SummaryResponse) -> None:
    request = ReadingRequest(reply, (), CheckIn(uuid4()), None)
    assert (await DirectReader().read(request)).summary_response is expected

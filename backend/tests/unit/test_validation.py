import math

import pytest

from app.domain.models import Answer, AnswerState, Question
from app.domain.understanding import Finding, Outcome, SleepWindow
from app.domain.validation import validate_finding

ANSWERED = Outcome.ANSWERED


def test_accepts_a_number_backed_by_the_patients_words(by_key: dict[str, Question]) -> None:
    finding = Finding("pain", ANSWERED, "a 3", number=3)
    answer = validate_finding(finding, by_key["pain"], "Maybe a 3.")
    assert answer == Answer(AnswerState.ANSWERED, 3, "a 3")


@pytest.mark.parametrize("number", [-1, 11, 12, 3.5, math.nan, math.inf, None])
def test_rejects_numbers_off_the_scale(by_key: dict[str, Question], number: float | None) -> None:
    finding = Finding("pain", ANSWERED, "that", number=number)
    assert validate_finding(finding, by_key["pain"], "that") is None


@pytest.mark.parametrize("number", [0, 10])
def test_accepts_both_ends_of_the_scale(by_key: dict[str, Question], number: float) -> None:
    finding = Finding("pain", ANSWERED, "that", number=number)
    assert validate_finding(finding, by_key["pain"], "that") is not None


@pytest.mark.parametrize("quote", ["", "a 9"])
def test_rejects_words_the_patient_did_not_say(by_key: dict[str, Question], quote: str) -> None:
    finding = Finding("pain", ANSWERED, quote, number=9)
    assert validate_finding(finding, by_key["pain"], "It's bad.") is None


def test_clock_times_beat_the_number_from_the_ai(by_key: dict[str, Question]) -> None:
    window = SleepWindow("22:00", "06:00", 60)
    finding = Finding("sleep_hours", ANSWERED, "In bed at 10", number=8, sleep_window=window)
    answer = validate_finding(finding, by_key["sleep_hours"], "In bed at 10, up at 6")
    assert answer is not None
    assert answer.value == 7


def test_rejects_impossible_clock_times(by_key: dict[str, Question]) -> None:
    finding = Finding(
        "sleep_hours", ANSWERED, "all day", number=8, sleep_window=SleepWindow("9pm", "6am")
    )
    assert validate_finding(finding, by_key["sleep_hours"], "all day") is None


def test_text_answers_are_copied_from_the_reply(by_key: dict[str, Question]) -> None:
    finding = Finding("symptoms", ANSWERED, "a RASH on my arm")
    answer = validate_finding(finding, by_key["symptoms"], "A rash on my arm. Is it the cream?")
    assert answer is not None
    assert answer.value == "A rash on my arm"


def test_no_symptoms_is_an_answer_with_an_empty_value(by_key: dict[str, Question]) -> None:
    finding = Finding("symptoms", Outcome.NOTHING_TO_REPORT, "No")
    answer = validate_finding(finding, by_key["symptoms"], "No.")
    assert answer == Answer(AnswerState.ANSWERED, None, "No")


def test_nothing_is_not_a_number(by_key: dict[str, Question]) -> None:
    finding = Finding("pain", Outcome.NOTHING_TO_REPORT, "nothing")
    assert validate_finding(finding, by_key["pain"], "nothing") is None


def test_declining_is_kept_without_a_value(by_key: dict[str, Question]) -> None:
    finding = Finding("pain", Outcome.DECLINED, "I'd rather not say", number=5)
    answer = validate_finding(finding, by_key["pain"], "I’d rather not say.")
    assert answer == Answer(AnswerState.DECLINED, None, "I’d rather not say")


def test_unclear_is_never_an_answer(by_key: dict[str, Question]) -> None:
    finding = Finding("pain", Outcome.UNCLEAR, "bad", number=8)
    assert validate_finding(finding, by_key["pain"], "It's bad.") is None

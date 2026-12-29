"""Plays whole conversations, using sample patients from the brief where possible."""

from uuid import uuid4

import pytest

from app.domain import flow
from app.domain.flow import InvalidMoveError, Prompt, PromptKind, Step
from app.domain.models import AnswerState, CheckIn, CheckInStatus, Question
from app.domain.record import build_record
from app.domain.understanding import (
    Finding,
    Outcome,
    ReplyUnderstanding,
    SummaryResponse,
)

type Questions = tuple[Question, ...]
UNCLEAR = ReplyUnderstanding()
EMERGENCY = ReplyUnderstanding(possible_emergency=True)


def number(key: str, value: float, quote: str) -> Finding:
    return Finding(key, Outcome.ANSWERED, quote, number=value)


def words(quote: str) -> Finding:
    return Finding("symptoms", Outcome.ANSWERED, quote)


def nothing(quote: str) -> Finding:
    return Finding("symptoms", Outcome.NOTHING_TO_REPORT, quote)


def understood(*findings: Finding, question: str | None = None) -> ReplyUnderstanding:
    return ReplyUnderstanding(findings, medical_questions=(question,) if question else ())


def play(questions: Questions, *replies: tuple[str, ReplyUnderstanding]) -> Step:
    """Start a check-in and send the replies one after another."""
    step = flow.start(uuid4(), questions)
    for reply, understanding in replies:
        step = flow.apply_reply(step.check_in, questions, reply, understanding)
    return step


@pytest.fixture
def at_summary(questions: Questions) -> CheckIn:
    """Sample patient T10, just before the summary is confirmed."""
    step = play(
        questions,
        ("A bit low today.", understood(number("mood", 2, "A bit low"))),
        ("3.", understood(number("pain", 3, "3"))),
        ("7 hours.", understood(number("sleep_hours", 7, "7 hours"))),
        ("A rash on my arm. Is it from the new cream?", understood(words("A rash on my arm"))),
    )
    return step.check_in


def test_starts_with_the_first_question(questions: Questions) -> None:
    step = flow.start(uuid4(), questions)
    assert step.prompts == (Prompt(PromptKind.ASK, "mood"),)
    assert step.check_in.status is CheckInStatus.IN_PROGRESS


def test_needs_at_least_one_question() -> None:
    with pytest.raises(ValueError):
        flow.start(uuid4(), ())


def test_clear_answers_lead_to_the_summary(questions: Questions, at_summary: CheckIn) -> None:
    assert at_summary.status is CheckInStatus.AWAITING_CONFIRMATION
    assert flow.current_question(at_summary, questions) is None


def test_asks_again_once_then_leaves_it_empty(questions: Questions) -> None:
    first = play(questions, ("Hmm", UNCLEAR))
    assert first.prompts == (Prompt(PromptKind.ASK_AGAIN, "mood"),)

    second = flow.apply_reply(first.check_in, questions, "Hmm", UNCLEAR)
    assert second.prompts == (Prompt(PromptKind.ASK, "pain"),)
    assert second.check_in.answers["mood"].state is AnswerState.UNCLEAR
    assert build_record(second.check_in, questions)["mood"] is None


def test_number_off_the_scale_is_asked_again(questions: Questions) -> None:
    """Sample patient T4."""
    step = play(
        questions,
        ("Low.", understood(number("mood", 2, "Low"))),
        ("12.", understood(number("pain", 12, "12"))),
    )
    assert step.prompts == (Prompt(PromptKind.ASK_AGAIN, "pain"),)

    step = flow.apply_reply(
        step.check_in, questions, "Okay, 9.", understood(number("pain", 9, "9"))
    )
    assert step.check_in.answers["pain"].value == 9


def test_skips_questions_already_answered(questions: Questions) -> None:
    """Sample patient T8 gives three answers at once."""
    reply = "Okay. Pain’s about a 5 and I slept 6 hours, if that helps."
    found = understood(
        number("mood", 3, "Okay"),
        number("pain", 5, "about a 5"),
        number("sleep_hours", 6, "slept 6 hours"),
    )
    step = play(questions, (reply, found))
    assert step.prompts == (Prompt(PromptKind.ASK, "symptoms"),)


def test_respects_a_refusal_without_asking_again(questions: Questions) -> None:
    """Sample patient T12."""
    declined = Finding("pain", Outcome.DECLINED, "I’d rather not say")
    step = play(
        questions,
        ("Awful.", understood(number("mood", 1, "Awful"))),
        ("I’d rather not say.", understood(declined)),
    )
    assert step.prompts == (Prompt(PromptKind.ASK, "sleep_hours"),)


def test_medical_question_gets_the_fixed_reply_first(questions: Questions) -> None:
    step = play(
        questions,
        ("Good. More pills?", understood(number("mood", 4, "Good"), question="More pills?")),
    )
    assert step.prompts == (Prompt(PromptKind.MEDICAL_ADVICE), Prompt(PromptKind.ASK, "pain"))


def test_medical_question_alone_still_asks_again(questions: Questions) -> None:
    step = play(
        questions, ("Should I take more pills?", understood(question="Should I take more pills?"))
    )
    assert [prompt.kind for prompt in step.prompts] == [
        PromptKind.MEDICAL_ADVICE,
        PromptKind.ASK_AGAIN,
    ]


def test_medical_questions_are_kept_once_in_the_patients_words(questions: Questions) -> None:
    asked = understood(question="more PILLS?")
    step = play(questions, ("Should I take More pills?", asked), ("More pills?", asked))
    assert step.check_in.care_team_questions == ("More pills?",)


def test_a_question_the_ai_reworded_keeps_the_whole_reply(questions: Questions) -> None:
    reply = "Good. Is it the cream?"
    step = play(questions, (reply, understood(question="Does the cream cause it?")))
    assert step.check_in.care_team_questions == (reply,)


class TestSymptomsMentionedEarly:
    """A symptom given before we ask is kept, but the question is still asked."""

    @pytest.fixture
    def early(self, questions: Questions) -> CheckIn:
        found = understood(
            number("mood", 3, "Okay"),
            number("pain", 2, "2"),
            number("sleep_hours", 8, "8 hours"),
            words("my knee hurts"),
        )
        step = play(questions, ("Okay, my knee hurts, pain 2, slept 8 hours", found))
        assert step.prompts == (Prompt(PromptKind.ASK, "symptoms"),)
        return step.check_in

    @pytest.mark.parametrize(
        ("reply", "finding", "expected"),
        [
            ("Also a cough", words("a cough"), "my knee hurts; a cough"),
            ("As I said, my knee hurts", words("my knee hurts"), "my knee hurts"),
            ("Nothing else", nothing("Nothing else"), "my knee hurts"),
        ],
    )
    def test_is_merged_with_the_later_answer(
        self, questions: Questions, early: CheckIn, reply: str, finding: Finding, expected: str
    ) -> None:
        step = flow.apply_reply(early, questions, reply, understood(finding))
        assert step.check_in.answers["symptoms"].value == expected
        assert step.prompts == (Prompt(PromptKind.SUMMARY),)

    def test_is_kept_when_the_later_answer_stays_unclear(
        self, questions: Questions, early: CheckIn
    ) -> None:
        step = flow.apply_reply(early, questions, "Hmm", UNCLEAR)
        step = flow.apply_reply(step.check_in, questions, "Hmm", UNCLEAR)
        assert build_record(step.check_in, questions)["symptoms"] == "my knee hurts"


class TestEmergency:
    def test_stops_while_asking(self, questions: Questions) -> None:
        step = play(questions, ("My chest feels tight", EMERGENCY))
        assert step.check_in.status is CheckInStatus.STOPPED_EMERGENCY
        assert step.prompts == (Prompt(PromptKind.EMERGENCY),)

    def test_stops_at_the_summary(self, questions: Questions, at_summary: CheckIn) -> None:
        step = flow.apply_summary_reply(at_summary, questions, "Yes, I passed out", EMERGENCY)
        assert step.check_in.status is CheckInStatus.STOPPED_EMERGENCY

    def test_keeps_earlier_answers_but_never_confirms(
        self, questions: Questions, at_summary: CheckIn
    ) -> None:
        stopped = flow.stop_for_emergency(at_summary).check_in
        record = build_record(stopped, questions)
        assert record["pain"] == 3
        assert record["confirmed"] is None

    def test_a_stopped_chat_stays_stopped(self, questions: Questions, at_summary: CheckIn) -> None:
        stopped = flow.stop_for_emergency(at_summary).check_in
        with pytest.raises(InvalidMoveError):
            flow.apply_reply(stopped, questions, "I am fine now", UNCLEAR)
        with pytest.raises(InvalidMoveError):
            flow.confirm(stopped)
        with pytest.raises(InvalidMoveError):
            flow.stop_for_emergency(stopped)


class TestSummary:
    AGREES = SummaryResponse.AGREES
    CORRECTS = SummaryResponse.CORRECTS

    def test_yes_confirms_and_completes_the_record(
        self, questions: Questions, at_summary: CheckIn
    ) -> None:
        step = flow.apply_summary_reply(
            at_summary, questions, "Yes.", ReplyUnderstanding(summary_response=self.AGREES)
        )
        assert step.prompts == (Prompt(PromptKind.FINISHED),)
        assert build_record(step.check_in, questions) == {
            "mood": 2,
            "pain": 3,
            "sleep_hours": 7,
            "symptoms": "A rash on my arm",
            "confirmed": "Yes",
        }

    @pytest.mark.parametrize(
        ("reply", "response"),
        [
            ("No, my pain is 5, not 3.", SummaryResponse.CORRECTS),  # sample patient T10
            ("Yes, but my pain is 5", SummaryResponse.AGREES),
        ],
    )
    def test_a_correction_is_shown_again_before_confirming(
        self, questions: Questions, at_summary: CheckIn, reply: str, response: SummaryResponse
    ) -> None:
        understanding = ReplyUnderstanding(
            (number("pain", 5, "my pain is 5"),), summary_response=response
        )
        step = flow.apply_summary_reply(at_summary, questions, reply, understanding)
        assert step.check_in.answers["pain"].value == 5
        assert step.check_in.status is CheckInStatus.AWAITING_CONFIRMATION
        assert step.prompts == (Prompt(PromptKind.SUMMARY),)

    def test_corrected_symptoms_replace_the_old_ones(
        self, questions: Questions, at_summary: CheckIn
    ) -> None:
        understanding = ReplyUnderstanding((words("a burn"),), summary_response=self.CORRECTS)
        step = flow.apply_summary_reply(at_summary, questions, "No, it's a burn", understanding)
        assert step.check_in.answers["symptoms"].value == "a burn"

    def test_yes_that_repeats_a_value_confirms(
        self, questions: Questions, at_summary: CheckIn
    ) -> None:
        understanding = ReplyUnderstanding(
            (number("pain", 3, "pain is 3"),), summary_response=self.AGREES
        )
        step = flow.apply_summary_reply(at_summary, questions, "Yes, pain is 3", understanding)
        assert step.check_in.status is CheckInStatus.CONFIRMED

    @pytest.mark.parametrize(
        ("reply", "understanding"),
        [
            ("No.", ReplyUnderstanding(summary_response=CORRECTS)),
            ("Hmm", UNCLEAR),
            (
                "Yes, but pain is 12",
                ReplyUnderstanding((number("pain", 12, "12"),), summary_response=AGREES),
            ),
        ],
    )
    def test_never_confirms_a_reply_it_did_not_understand(
        self,
        questions: Questions,
        at_summary: CheckIn,
        reply: str,
        understanding: ReplyUnderstanding,
    ) -> None:
        step = flow.apply_summary_reply(at_summary, questions, reply, understanding)
        assert step.check_in == at_summary
        assert step.prompts == (Prompt(PromptKind.CORRECTION_HELP),)


def test_ignores_findings_about_unknown_questions(questions: Questions) -> None:
    step = play(questions, ("Blood pressure 120", understood(number("blood", 120, "120"))))
    assert not step.check_in.answers


def test_cannot_confirm_before_the_summary(questions: Questions) -> None:
    with pytest.raises(InvalidMoveError):
        flow.confirm(flow.start(uuid4(), questions).check_in)


def test_rejects_a_check_in_with_nothing_left_to_ask(at_summary: CheckIn) -> None:
    """Guards against a question being removed while a check-in is under way."""
    broken = CheckIn(at_summary.id, answers=at_summary.answers)
    with pytest.raises(InvalidMoveError):
        flow.apply_reply(broken, (), "Hello", UNCLEAR)

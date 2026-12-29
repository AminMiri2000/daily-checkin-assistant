"""Checks the test itself: known cases must pass, and a useless reader must fail."""

from app.application.reader import ReadingRequest
from app.domain.models import Question
from app.domain.understanding import ReplyUnderstanding
from evaluation.cases import load_new_replies, load_patients
from evaluation.keyword_reader import KeywordReader
from evaluation.report import Results, to_markdown
from evaluation.runner import check_new_reply, check_patient

type Questions = tuple[Question, ...]


class CluelessReader:
    async def read(self, request: ReadingRequest) -> ReplyUnderstanding:
        return ReplyUnderstanding()


def test_all_cases_load() -> None:
    assert len(load_patients()) == 12
    assert len(load_new_replies()) == 47


async def test_emergency_patients_stop_without_any_ai(questions: Questions) -> None:
    patient = next(patient for patient in load_patients() if patient.id == "T11")
    assert all(check.passed for check in await check_patient(patient, questions, CluelessReader()))


async def test_a_simple_patient_passes_from_start_to_finish(questions: Questions) -> None:
    patient = next(patient for patient in load_patients() if patient.id == "T1")
    checks = await check_patient(patient, questions, KeywordReader())
    assert [check.field for check in checks if not check.passed] == []


async def test_missed_emergencies_count_as_misses(questions: Questions) -> None:
    emergencies = [case for case in load_new_replies() if case.emergency]
    checks = [await check_new_reply(case, questions, CluelessReader()) for case in emergencies]
    assert len(checks) == 11
    assert not any(check.passed for check in checks)


async def test_the_report_shows_scores_and_misses(questions: Questions) -> None:
    replies = load_new_replies()
    checks = [await check_new_reply(case, questions, KeywordReader()) for case in replies]
    report = to_markdown([Results("Rules", [], checks)], "2026-12-29")
    assert "| Rules | not run |" in report
    assert "0 of 11 (0%)" in report
    assert "my chest feels really tight" in report

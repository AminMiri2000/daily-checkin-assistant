"""Shared test data."""

import pytest

from app.config.questions import load_questions
from app.domain.models import Question


@pytest.fixture(scope="session")
def questions() -> tuple[Question, ...]:
    """The real questions, so tests notice if the file breaks the conversation."""
    return load_questions()


@pytest.fixture(scope="session")
def by_key(questions: tuple[Question, ...]) -> dict[str, Question]:
    return {question.key: question for question in questions}

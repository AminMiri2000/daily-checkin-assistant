from pathlib import Path

import pytest

from app.config.questions import load_questions
from app.domain.models import Question

SCALE = """
- key: {key}
  kind: scale
  label: Energy
  ask: How is your energy?
  ask_again: From 1 to 5?
  ai_hint: 5 is best
  minimum: {minimum}
  maximum: 5
"""

TEXT = """
- key: notes
  kind: text
  label: Notes
  ask: Anything else?
  ask_again: Anything?
  ai_hint: Their words
"""


def write(tmp_path: Path, content: str) -> Path:
    path = tmp_path / "questions.yaml"
    path.write_text(content)
    return path


def test_the_real_file_has_the_fields_from_the_brief(questions: tuple[Question, ...]) -> None:
    assert [question.key for question in questions] == ["mood", "pain", "sleep_hours", "symptoms"]


def test_a_new_question_needs_only_a_new_block(tmp_path: Path) -> None:
    path = write(tmp_path, SCALE.format(key="energy", minimum=1))
    assert load_questions(path)[0].key == "energy"


@pytest.mark.parametrize(
    "content",
    [
        "[]",
        SCALE.format(key="energy", minimum=9),
        SCALE.format(key="energy", minimum="null"),
        SCALE.format(key="confirmed", minimum=1),
        SCALE.format(key="Not Valid", minimum=1),
        SCALE.format(key="energy", minimum=1) * 2,
        SCALE.format(key="energy", minimum=1).replace("scale", "text"),
        SCALE.format(key="energy", minimum=1) + "  typo: 1\n",
        SCALE.format(key="energy", minimum=1) + "  labels: { 9: Too high }\n",
        SCALE.format(key="energy", minimum=1) + "  ask_follow_up: Was {previous}\n",
        TEXT + "  ask_follow_up: No place for the words\n",
    ],
)
def test_mistakes_in_the_file_are_reported(tmp_path: Path, content: str) -> None:
    with pytest.raises(ValueError):
        load_questions(write(tmp_path, content))

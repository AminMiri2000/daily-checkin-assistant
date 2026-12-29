"""Loads and checks ``questions.yaml``. A mistake stops the app at startup."""

from pathlib import Path
from typing import Self

import yaml
from pydantic import BaseModel, ConfigDict, Field, TypeAdapter, model_validator

from app.domain.models import Question, QuestionKind

DEFAULT_QUESTIONS_FILE = Path(__file__).with_name("questions.yaml")
_RESERVED_KEYS = {"confirmed"}  # already a field in every record


class _QuestionEntry(BaseModel):
    """One block of the file. Unknown fields are rejected, to catch typing mistakes."""

    model_config = ConfigDict(extra="forbid")

    key: str = Field(pattern=r"^[a-z][a-z0-9_]*$")
    kind: QuestionKind
    label: str = Field(min_length=1)
    ask: str = Field(min_length=1)
    ask_again: str = Field(min_length=1)
    ai_hint: str = Field(min_length=1)
    ask_follow_up: str | None = None
    minimum: float | None = None
    maximum: float | None = None
    labels: dict[int, str] = Field(default_factory=dict)

    @model_validator(mode="after")
    def _check_follow_up(self) -> Self:
        if self.ask_follow_up is not None:
            if self.kind is not QuestionKind.TEXT:
                raise ValueError("only a text question can have ask_follow_up")
            if "{previous}" not in self.ask_follow_up:
                raise ValueError("ask_follow_up must contain {previous}")
        return self

    @model_validator(mode="after")
    def _check_range(self) -> Self:
        if self.kind is QuestionKind.TEXT:
            if self.minimum is not None or self.maximum is not None:
                raise ValueError("a text question cannot have a range")
        elif self.minimum is None or self.maximum is None:
            raise ValueError("a number question needs a minimum and a maximum")
        elif self.minimum >= self.maximum:
            raise ValueError("minimum must be lower than maximum")
        elif any(not self.minimum <= value <= self.maximum for value in self.labels):
            raise ValueError("every label needs a value inside the range")
        return self


_ENTRIES = TypeAdapter(list[_QuestionEntry])


def load_questions(path: Path = DEFAULT_QUESTIONS_FILE) -> tuple[Question, ...]:
    """Read the questions in the order they will be asked."""
    entries = _ENTRIES.validate_python(yaml.safe_load(path.read_text(encoding="utf-8")))
    keys = [entry.key for entry in entries]
    if not keys:
        raise ValueError("questions.yaml needs at least one question")
    if len(set(keys)) != len(keys) or _RESERVED_KEYS & set(keys):
        raise ValueError("every question needs its own key, and 'confirmed' is reserved")
    return tuple(Question(**entry.model_dump()) for entry in entries)

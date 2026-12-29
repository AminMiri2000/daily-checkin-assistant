"""Loads the test cases."""

from pathlib import Path

import yaml
from pydantic import BaseModel, ConfigDict, TypeAdapter

_FOLDER = Path(__file__).parent

# A number, a list of accepted wordings, a keyword such as "again", or nothing.
type Expected = float | list[str] | str | None


class _Case(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class PatientReply(_Case):
    first: str
    again: str | None = None


class Patient(_Case):
    id: str
    replies: dict[str, PatientReply]
    record: dict[str, Expected]
    stops: bool = False
    questions: list[str] = []  # medical questions the record must keep


class NewReply(_Case):
    asked: str
    reply: str
    expect: Expected = None
    emergency: bool = False
    advice: bool = False
    last_time: str | None = None  # the patient's answer in the last check-in


def load_patients() -> list[Patient]:
    return TypeAdapter(list[Patient]).validate_python(_read("patients.yaml"))


def load_new_replies() -> list[NewReply]:
    return TypeAdapter(list[NewReply]).validate_python(_read("new_replies.yaml"))


def _read(name: str) -> object:
    return yaml.safe_load((_FOLDER / name).read_text(encoding="utf-8"))

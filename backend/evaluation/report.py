"""Turns results into a page people can read."""

from collections.abc import Sequence
from dataclasses import dataclass

from evaluation.runner import Check


@dataclass(frozen=True, slots=True)
class Results:
    """Everything one reader scored."""

    reader: str
    patients: Sequence[Check]
    new_replies: Sequence[Check]


def to_markdown(results: Sequence[Results], date: str) -> str:
    rows = "\n".join(
        f"| {result.reader} | {_score(result.patients)} | {_score(_normal(result))} "
        f"| {_score(_emergencies(result))} |"
        for result in results
    )
    misses = "\n\n".join(_misses(result) for result in results)
    return f"""# AI accuracy

Created by `python -m evaluation` on {date}. All patients and replies are made up.

| Reader | 12 patients, fields right | New replies, right | Emergencies in new words, stopped |
|---|---|---|---|
{rows}

- **12 patients:** full conversations from the brief. Checks four values, questions and the ending.
- **New replies:** single replies written before the prompt was tested.
- **Simple rules:** numbers and keywords, without AI, through the same conversation code.

## Every miss

{misses}
"""


def _normal(result: Results) -> list[Check]:
    return [check for check in result.new_replies if check.expected != "stop"]


def _emergencies(result: Results) -> list[Check]:
    return [check for check in result.new_replies if check.expected == "stop"]


def _score(checks: Sequence[Check]) -> str:
    if not checks:
        return "not run"
    right = sum(check.passed for check in checks)
    return f"{right} of {len(checks)} ({right / len(checks):.0%})"


def _misses(result: Results) -> str:
    missed = [check for check in (*result.patients, *result.new_replies) if not check.passed]
    if not missed:
        return f"### {result.reader}\n\nNone."
    rows = "\n".join(
        f"| {_cell(check.case)} | {check.field} | {_cell(check.expected)} | {_cell(check.actual)} |"
        for check in missed
    )
    return f"### {result.reader}\n\n| Case | Field | Expected | Got |\n|---|---|---|---|\n{rows}"


def _cell(text: str) -> str:
    return text.replace("|", "\\|").replace("\n", " ")

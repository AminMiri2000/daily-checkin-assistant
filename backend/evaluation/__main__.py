"""Measures how well an AI reads replies.

python -m evaluation --provider gemini
python -m evaluation --provider gemini --runs 3    to see how consistent it is
python -m evaluation --provider gemini --quick     two patients, to test a new key
"""

import argparse
import asyncio
import os
from datetime import date
from pathlib import Path

from app.application.reader import ReadingRequest, ReplyReader
from app.config.providers import load_providers
from app.config.questions import load_questions
from app.domain.understanding import ReplyUnderstanding
from app.infrastructure.ai.factory import create_reader
from evaluation.cases import NewReply, Patient, load_new_replies, load_patients
from evaluation.keyword_reader import KeywordReader
from evaluation.report import Results, to_markdown
from evaluation.runner import check_new_reply, check_patient

_RESULTS_FOLDER = Path(__file__).parent / "results"
_TIMEOUT_SECONDS = 60
_RETRIES = 4  # unlike the chat, a test can afford to wait and try again


class PacedReader:
    """Waits between requests, to stay inside a free plan's limit per minute."""

    def __init__(self, reader: ReplyReader, requests_per_minute: int | None) -> None:
        self._reader = reader
        self._pause = 60 / requests_per_minute if requests_per_minute else 0
        self._next_start = 0.0

    async def read(self, request: ReadingRequest) -> ReplyUnderstanding:
        clock = asyncio.get_running_loop().time
        await asyncio.sleep(max(0.0, self._next_start - clock()))
        self._next_start = clock() + self._pause
        print(".", end="", flush=True)
        return await self._reader.read(request)


async def _evaluate(
    name: str, reader: ReplyReader, patients: list[Patient], replies: list[NewReply]
) -> Results:
    questions = load_questions()
    patient_checks = [
        check for patient in patients for check in await check_patient(patient, questions, reader)
    ]
    reply_checks = [await check_new_reply(reply, questions, reader) for reply in replies]
    return Results(name, patient_checks, reply_checks)


async def _main() -> None:
    providers = load_providers()
    parser = argparse.ArgumentParser(prog="evaluation", description="Measure AI accuracy")
    parser.add_argument("--provider", required=True, choices=list(providers))
    parser.add_argument("--quick", action="store_true", help="only two patients, nothing saved")
    parser.add_argument("--runs", type=int, default=1, choices=range(1, 6))
    arguments = parser.parse_args()

    provider = providers[arguments.provider]
    try:
        reader = create_reader(
            provider.name,
            providers,
            os.environ,
            timeout_seconds=_TIMEOUT_SECONDS,
            max_retries=_RETRIES,
        )
    except ValueError as error:
        parser.error(str(error))

    patients, replies = load_patients(), load_new_replies()
    if arguments.quick:
        patients, replies = patients[1:3], []

    paced = PacedReader(reader, provider.requests_per_minute)
    label = f"{provider.name} ({provider.model})"
    results = []
    for run in range(1, arguments.runs + 1):
        name = f"{label}, run {run}" if arguments.runs > 1 else label
        results.append(await _evaluate(name, paced, patients, replies))
    results.append(await _evaluate("Simple rules, no AI", KeywordReader(), patients, replies))
    report = to_markdown(results, date.today().isoformat())
    print(f"\n\n{report}")

    if not arguments.quick:
        _RESULTS_FOLDER.mkdir(exist_ok=True)
        path = _RESULTS_FOLDER / f"{provider.name}.md"
        path.write_text(report, encoding="utf-8")
        print(f"Saved to {path}")


if __name__ == "__main__":
    asyncio.run(_main())

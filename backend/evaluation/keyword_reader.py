"""A fair attempt without AI: numbers and keywords only.

It answers the question "would a simple rule do just as well?".
"""

import re

from app.application.reader import ReadingRequest
from app.domain.models import Question, QuestionKind
from app.domain.understanding import (
    Finding,
    Outcome,
    ReplyUnderstanding,
    SummaryResponse,
)

_NUMBER_WORDS = {
    "zero": 0, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5,
    "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10,
}  # fmt: skip
_MOOD_WORDS = {
    "awful": 1, "terrible": 1, "very low": 1, "low": 2, "bad": 2, "down": 2, "okay": 3,
    "ok": 3, "so-so": 3, "great": 5, "excellent": 5, "very good": 5, "good": 4, "fine": 4,
}  # fmt: skip
_NUMBER = re.compile(rf"\d+(?:\.\d+)?|\b(?:{'|'.join(_NUMBER_WORDS)})\b", re.IGNORECASE)
_REFUSAL = re.compile(r"rather not|skip|don.t want", re.IGNORECASE)
_NOTHING = re.compile(r"^\s*(no|none|nothing)\b", re.IGNORECASE)
_QUESTION = re.compile(r"[^.!?]+\?")
_YES = re.compile(r"^\s*(yes|yep|yeah|correct)\b", re.IGNORECASE)


class KeywordReader:
    async def read(self, request: ReadingRequest) -> ReplyUnderstanding:
        if request.current is None:
            return _read_summary_reply(request)
        finding = _read_answer(request.current, request.reply)
        questions = tuple(match.strip() for match in _QUESTION.findall(request.reply))
        return ReplyUnderstanding((finding,) if finding else (), medical_questions=questions)


def _read_answer(question: Question, reply: str) -> Finding | None:
    refusal = _REFUSAL.search(reply)
    if refusal:
        return Finding(question.key, Outcome.DECLINED, refusal.group())
    if question.kind is QuestionKind.TEXT:
        nothing = _NOTHING.search(reply)
        if nothing:
            return Finding(question.key, Outcome.NOTHING_TO_REPORT, nothing.group().strip())
        return Finding(question.key, Outcome.ANSWERED, reply.strip().rstrip("."))
    if question.key == "mood":
        for word, value in _MOOD_WORDS.items():
            if re.search(rf"\b{word}\b", reply, re.IGNORECASE):
                return Finding(question.key, Outcome.ANSWERED, word, number=value)
        return None
    number = _NUMBER.search(reply)
    if number is None:
        return None
    return Finding(question.key, Outcome.ANSWERED, number.group(), number=_to_number(number[0]))


def _read_summary_reply(request: ReadingRequest) -> ReplyUnderstanding:
    if _YES.search(request.reply):
        return ReplyUnderstanding(summary_response=SummaryResponse.AGREES)
    for question in request.questions:
        found = re.search(rf"\b{question.key}\b\D*(\d+)", request.reply, re.IGNORECASE)
        if found:
            finding = Finding(
                question.key, Outcome.ANSWERED, found.group(), number=float(found.group(1))
            )
            return ReplyUnderstanding((finding,), summary_response=SummaryResponse.CORRECTS)
    return ReplyUnderstanding(summary_response=SummaryResponse.CORRECTS)


def _to_number(text: str) -> float:
    word = text.lower()
    return _NUMBER_WORDS[word] if word in _NUMBER_WORDS else float(text)

"""Chat messages and their fixed wording. The AI never writes any of this."""

from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from enum import StrEnum
from uuid import UUID, uuid4

from app.domain.flow import Prompt, PromptKind
from app.domain.models import Question
from app.domain.safety import EMERGENCY_MESSAGE


class Author(StrEnum):
    PATIENT = "patient"
    ASSISTANT = "assistant"


@dataclass(frozen=True, slots=True)
class ChatMessage:
    id: UUID
    author: Author
    kind: str  # "greeting", "reply" or a PromptKind
    text: str


_MAX_QUOTE_LENGTH = 150  # keeps a follow-up question readable

_GREETING = (
    "Hi! This check-in takes about a minute. Answer in your own words, and skip anything "
    "you would rather not share."
)

_FIXED_TEXT = {
    PromptKind.MEDICAL_ADVICE: (
        "I can't give medical advice. I have added your question to your record. Please also "
        "ask your care team directly, because nobody is monitoring this chat."
    ),
    PromptKind.SUMMARY: "Thank you. Here is what I noted. Is this summary right?",
    PromptKind.CORRECTION_HELP: (
        'What should I change? You can say, for example, "My pain is 5". '
        "If it all looks right, say yes."
    ),
    PromptKind.EMERGENCY: EMERGENCY_MESSAGE,
    PromptKind.FINISHED: "Thank you. Your check-in is complete.",
}


def greeting() -> ChatMessage:
    return ChatMessage(uuid4(), Author.ASSISTANT, "greeting", _GREETING)


def patient_message(message_id: UUID, text: str) -> ChatMessage:
    return ChatMessage(message_id, Author.PATIENT, "reply", text)


def assistant_messages(
    prompts: Iterable[Prompt],
    questions: Sequence[Question],
    previous: Mapping[str, float | str],
) -> list[ChatMessage]:
    return [
        ChatMessage(uuid4(), Author.ASSISTANT, prompt.kind, _wording(prompt, questions, previous))
        for prompt in prompts
    ]


def _wording(
    prompt: Prompt, questions: Sequence[Question], previous: Mapping[str, float | str]
) -> str:
    if prompt.question_key is None:
        return _FIXED_TEXT[prompt.kind]
    question = next(q for q in questions if q.key == prompt.question_key)
    if prompt.kind is PromptKind.ASK_AGAIN:
        return question.ask_again
    last_answer = previous.get(question.key)
    if question.ask_follow_up and isinstance(last_answer, str):
        return question.ask_follow_up.replace("{previous}", _shorten(last_answer))
    return question.ask


def _shorten(text: str) -> str:
    return text if len(text) <= _MAX_QUOTE_LENGTH else f"{text[:_MAX_QUOTE_LENGTH].rstrip()}…"

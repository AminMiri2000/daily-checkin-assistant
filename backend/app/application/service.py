"""The use cases behind the page: start a check-in, look at it and reply to it."""

from collections.abc import Sequence
from enum import StrEnum
from uuid import UUID, uuid4

from app.application.conversation import handle_reply
from app.application.direct_reader import DirectReader
from app.application.messages import assistant_messages, greeting, patient_message
from app.application.reader import ReplyReader
from app.application.store import (
    CheckInNotFoundError,
    CheckInStore,
    ConflictError,
    StoredCheckIn,
)
from app.domain import flow
from app.domain.models import Question


class ReplyMode(StrEnum):
    WRITTEN = "written"  # free text, read by the AI
    DIRECT = "direct"  # a tapped button or a simple field, no AI needed


class CheckInService:
    def __init__(
        self, store: CheckInStore, reader: ReplyReader, questions: Sequence[Question]
    ) -> None:
        self._store = store
        self._readers: dict[ReplyMode, ReplyReader] = {
            ReplyMode.WRITTEN: reader,
            ReplyMode.DIRECT: DirectReader(),
        }
        self._questions = questions

    async def start(self) -> StoredCheckIn:
        step = flow.start(uuid4(), self._questions)
        messages = [greeting(), *assistant_messages(step.prompts, self._questions)]
        return await self._store.create(step.check_in, messages)

    async def get(self, check_in_id: UUID) -> StoredCheckIn:
        stored = await self._store.load(check_in_id)
        if stored is None:
            raise CheckInNotFoundError
        return stored

    async def reply(
        self,
        check_in_id: UUID,
        message_id: UUID,
        text: str,
        mode: ReplyMode,
        change_key: str | None = None,
    ) -> StoredCheckIn:
        """Handle one reply. Sending the same message twice has no further effect.

        ``change_key`` names the answer the patient chose to change at the summary.
        """
        change = self._question(change_key) if change_key else None
        stored = await self.get(check_in_id)
        if _contains(stored, message_id):
            return stored

        # The AI can take seconds. No database connection is held while waiting.
        step = await handle_reply(
            stored.check_in, self._questions, text, self._readers[mode], change
        )

        new = [
            patient_message(message_id, f"{change.label}: {text}" if change else text),
            *assistant_messages(step.prompts, self._questions),
        ]
        try:
            return await self._store.save(stored, step.check_in, new)
        except ConflictError:
            # If the first copy of this same message won the race, all is well.
            latest = await self.get(check_in_id)
            if _contains(latest, message_id):
                return latest
            raise

    def _question(self, key: str) -> Question:
        for question in self._questions:
            if question.key == key:
                return question
        raise flow.InvalidMoveError(f"There is no question '{key}'")


def _contains(stored: StoredCheckIn, message_id: UUID) -> bool:
    return any(message.id == message_id for message in stored.messages)

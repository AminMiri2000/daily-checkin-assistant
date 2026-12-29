"""The race between two copies of one message, made to happen every time."""

from collections.abc import Sequence
from datetime import datetime
from uuid import UUID, uuid4

import pytest

from app.application.messages import ChatMessage
from app.application.service import CheckInService, ReplyMode
from app.application.store import ConflictError, StoredCheckIn
from app.domain.models import CheckIn, Question
from tests.fakes import ScriptedReader


class LosingStore:
    """Another server always saves first, with the given message ID."""

    def __init__(self, winner: UUID) -> None:
        self._winner = winner
        self._stored: StoredCheckIn | None = None

    async def create(
        self, check_in: CheckIn, messages: Sequence[ChatMessage], patient_id: UUID | None
    ) -> StoredCheckIn:
        self._stored = StoredCheckIn(check_in, tuple(messages), 1)
        return self._stored

    async def load_last_confirmed(self, patient_id: UUID, since: datetime) -> CheckIn | None:
        return None

    async def load(self, check_in_id: UUID) -> StoredCheckIn | None:
        return self._stored

    async def save(
        self, previous: StoredCheckIn, check_in: CheckIn, new_messages: Sequence[ChatMessage]
    ) -> StoredCheckIn:
        first, *others = new_messages
        winner = ChatMessage(self._winner, first.author, first.kind, first.text)
        self._stored = StoredCheckIn(check_in, (*previous.messages, winner, *others), 2)
        raise ConflictError


async def test_losing_to_the_same_message_is_fine(questions: tuple[Question, ...]) -> None:
    message = uuid4()
    service = CheckInService(LosingStore(message), ScriptedReader({}), questions)
    check_in = (await service.start()).check_in
    stored = await service.reply(check_in.id, message, "4", ReplyMode.DIRECT)
    assert stored.check_in.answers["mood"].value == 4


async def test_losing_to_another_message_is_reported(questions: tuple[Question, ...]) -> None:
    service = CheckInService(LosingStore(uuid4()), ScriptedReader({}), questions)
    check_in = (await service.start()).check_in
    with pytest.raises(ConflictError):
        await service.reply(check_in.id, uuid4(), "4", ReplyMode.DIRECT)

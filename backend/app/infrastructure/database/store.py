"""Keeps check-ins in PostgreSQL."""

from collections.abc import Sequence
from dataclasses import asdict
from datetime import datetime
from types import MappingProxyType
from typing import Any
from uuid import UUID

from sqlalchemy import CursorResult, insert, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncEngine

from app.application.messages import Author, ChatMessage
from app.application.store import ConflictError, StoredCheckIn
from app.domain.models import Answer, AnswerState, CheckIn, CheckInStatus
from app.infrastructure.database.tables import CheckInRow, MessageRow

_FIRST_VERSION = 1


class PostgresCheckInStore:
    def __init__(self, engine: AsyncEngine) -> None:
        self._engine = engine

    async def create(
        self, check_in: CheckIn, messages: Sequence[ChatMessage], patient_id: UUID | None
    ) -> StoredCheckIn:
        async with self._engine.begin() as connection:
            await connection.execute(
                insert(CheckInRow).values(
                    id=check_in.id,
                    patient_id=patient_id,
                    version=_FIRST_VERSION,
                    **_to_columns(check_in),
                )
            )
            await _add_messages(connection, check_in.id, messages, first_position=0)
        return StoredCheckIn(check_in, tuple(messages), _FIRST_VERSION)

    async def load(self, check_in_id: UUID) -> StoredCheckIn | None:
        async with self._engine.connect() as connection:
            row = (
                await connection.execute(
                    select(CheckInRow.__table__).where(CheckInRow.id == check_in_id)
                )
            ).one_or_none()
            if row is None:
                return None
            message_rows = await connection.execute(
                select(MessageRow.__table__)
                .where(MessageRow.check_in_id == check_in_id)
                .order_by(MessageRow.position)
            )
            messages = tuple(
                ChatMessage(m.id, Author(m.author), m.kind, m.body) for m in message_rows
            )
        return StoredCheckIn(_from_row(row), messages, row.version)

    async def load_last_confirmed(self, patient_id: UUID, since: datetime) -> CheckIn | None:
        async with self._engine.connect() as connection:
            row = (
                await connection.execute(
                    select(CheckInRow.__table__)
                    .where(
                        CheckInRow.patient_id == patient_id,
                        CheckInRow.status == CheckInStatus.CONFIRMED,
                        CheckInRow.created_at >= since,
                    )
                    .order_by(CheckInRow.created_at.desc())
                    .limit(1)
                )
            ).one_or_none()
        return _from_row(row) if row else None

    async def save(
        self, previous: StoredCheckIn, check_in: CheckIn, new_messages: Sequence[ChatMessage]
    ) -> StoredCheckIn:
        version = previous.version + 1
        try:
            async with self._engine.begin() as connection:
                # Only changes the row if nobody saved it since we loaded it.
                result: CursorResult[Any] = await connection.execute(
                    update(CheckInRow)
                    .where(CheckInRow.id == check_in.id, CheckInRow.version == previous.version)
                    .values(version=version, **_to_columns(check_in))
                )
                if result.rowcount == 0:
                    raise ConflictError
                await _add_messages(
                    connection, check_in.id, new_messages, first_position=len(previous.messages)
                )
        except IntegrityError as error:  # this message ID was already used
            raise ConflictError from error
        return StoredCheckIn(check_in, (*previous.messages, *new_messages), version)


async def _add_messages(
    connection: AsyncConnection,
    check_in_id: UUID,
    messages: Sequence[ChatMessage],
    first_position: int,
) -> None:
    rows = [
        {
            "id": message.id,
            "check_in_id": check_in_id,
            "position": position,
            "author": message.author,
            "kind": message.kind,
            "body": message.text,
        }
        for position, message in enumerate(messages, start=first_position)
    ]
    await connection.execute(insert(MessageRow), rows)


def _to_columns(check_in: CheckIn) -> dict[str, Any]:
    return {
        "status": check_in.status,
        "answers": {key: asdict(answer) for key, answer in check_in.answers.items()},
        "asked_again": sorted(check_in.asked_again),
        "care_team_questions": list(check_in.care_team_questions),
        "previous": dict(check_in.previous),
    }


def _from_row(row: Any) -> CheckIn:
    answers = {
        key: Answer(AnswerState(saved["state"]), saved["value"], saved["quote"])
        for key, saved in row.answers.items()
    }
    return CheckIn(
        id=row.id,
        status=CheckInStatus(row.status),
        answers=MappingProxyType(answers),
        asked_again=frozenset(row.asked_again),
        care_team_questions=tuple(row.care_team_questions),
        previous=MappingProxyType(row.previous),
    )

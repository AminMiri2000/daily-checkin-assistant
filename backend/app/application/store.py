"""What the application needs from storage, without saying which database it is."""

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Protocol
from uuid import UUID

from app.application.messages import ChatMessage
from app.domain.models import CheckIn


@dataclass(frozen=True, slots=True)
class StoredCheckIn:
    check_in: CheckIn
    messages: tuple[ChatMessage, ...]
    version: int


class CheckInStore(Protocol):
    async def create(self, check_in: CheckIn, messages: Sequence[ChatMessage]) -> StoredCheckIn: ...

    async def load(self, check_in_id: UUID) -> StoredCheckIn | None: ...

    async def save(
        self, previous: StoredCheckIn, check_in: CheckIn, new_messages: Sequence[ChatMessage]
    ) -> StoredCheckIn:
        """Save one move. Raises ConflictError if someone else saved since ``previous``."""
        ...


class CheckInNotFoundError(Exception):
    pass


class ConflictError(Exception):
    """Another reply to the same check-in was saved first."""

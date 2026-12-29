"""Tries several AIs in order, so one outage or used-up quota does not stop the chat."""

import asyncio
import logging
from collections.abc import Sequence

from app.application.reader import ReaderUnavailableError, ReadingRequest, ReplyReader
from app.domain.understanding import ReplyUnderstanding

# Most failures of free services last a moment, so the whole list is tried twice.
_ROUNDS = 2
_PAUSE_SECONDS = 1.0

_log = logging.getLogger(__name__)


class ReaderChain:
    def __init__(
        self,
        readers: Sequence[tuple[str, ReplyReader]],
        max_concurrent: int,
        pause_seconds: float = _PAUSE_SECONDS,
    ) -> None:
        if not readers:
            raise ValueError("At least one AI is needed")
        self._readers = tuple(readers)
        self._pause_seconds = pause_seconds
        self._slots = asyncio.Semaphore(max_concurrent)

    async def read(self, request: ReadingRequest) -> ReplyUnderstanding:
        async with self._slots:
            for round_number in range(_ROUNDS):
                if round_number > 0:
                    await asyncio.sleep(self._pause_seconds)
                for name, reader in self._readers:
                    try:
                        return await reader.read(request)
                    except ReaderUnavailableError as error:
                        # Log the reason only. A patient's words never go into the log.
                        _log.warning("AI provider %s failed: %s", name, error)
        raise ReaderUnavailableError("Every AI provider failed")

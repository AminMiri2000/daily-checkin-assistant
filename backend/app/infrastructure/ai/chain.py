"""Tries several AIs in order, so one outage or used-up quota does not stop the chat."""

import asyncio
import logging
from collections.abc import Sequence

from app.application.reader import ReaderUnavailableError, ReadingRequest, ReplyReader
from app.domain.understanding import ReplyUnderstanding

_log = logging.getLogger(__name__)


class ReaderChain:
    def __init__(self, readers: Sequence[tuple[str, ReplyReader]], max_concurrent: int) -> None:
        if not readers:
            raise ValueError("At least one AI is needed")
        self._readers = tuple(readers)
        self._slots = asyncio.Semaphore(max_concurrent)

    async def read(self, request: ReadingRequest) -> ReplyUnderstanding:
        async with self._slots:
            for name, reader in self._readers:
                try:
                    return await reader.read(request)
                except ReaderUnavailableError as error:
                    # Log the reason only. A patient's words never go into the log.
                    _log.warning("AI provider %s failed: %s", name, error)
        raise ReaderUnavailableError("Every AI provider failed")

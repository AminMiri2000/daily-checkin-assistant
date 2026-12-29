"""What the application needs to turn speech into text."""

from typing import Protocol


class Transcriber(Protocol):
    async def transcribe(self, audio: bytes, content_type: str) -> str: ...


class TranscriberUnavailableError(Exception):
    """Speech cannot be turned into text right now. The patient can still type."""

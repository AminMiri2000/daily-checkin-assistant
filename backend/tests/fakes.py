"""Stand-ins for the AI."""

from app.application.reader import ReaderUnavailableError, ReadingRequest
from app.domain.understanding import ReplyUnderstanding


class ScriptedReader:
    """Knows some replies. Any other reply counts as "the AI is unavailable"."""

    def __init__(self, script: dict[str, ReplyUnderstanding]) -> None:
        self._script = script
        self.replies: list[str] = []

    async def read(self, request: ReadingRequest) -> ReplyUnderstanding:
        self.replies.append(request.reply)
        try:
            return self._script[request.reply]
        except KeyError:
            raise ReaderUnavailableError("not in the script") from None

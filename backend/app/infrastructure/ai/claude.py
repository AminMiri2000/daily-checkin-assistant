"""Reads replies through the Claude API."""

from collections.abc import Mapping
from typing import Any

from anthropic import AnthropicError, AsyncAnthropic
from pydantic import ValidationError

from app.application.reader import ReaderUnavailableError, ReadingRequest
from app.domain.understanding import ReplyUnderstanding
from app.infrastructure.ai.prompt import system_prompt, user_prompt
from app.infrastructure.ai.reading import AiReading

_MAX_TOKENS = 1024  # a reading is short, so this is plenty


class ClaudeReader:
    def __init__(self, client: AsyncAnthropic, model: str, options: Mapping[str, Any]) -> None:
        self._client = client
        self._model = model
        self._options = options

    async def read(self, request: ReadingRequest) -> ReplyUnderstanding:
        try:
            message = await self._client.messages.parse(
                model=self._model,
                max_tokens=_MAX_TOKENS,
                system=system_prompt(request),
                messages=[{"role": "user", "content": user_prompt(request)}],
                output_format=AiReading,
                **self._options,
            )
        except (AnthropicError, ValidationError) as error:
            raise ReaderUnavailableError(type(error).__name__) from error

        if message.parsed_output is None:
            raise ReaderUnavailableError("The AI returned no reading")
        return message.parsed_output.to_domain()

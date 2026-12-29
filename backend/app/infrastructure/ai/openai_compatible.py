"""Reads replies through any service that offers the OpenAI-style API.

Gemini, Groq, Ollama and many others do, so one class covers them all.
"""

from collections.abc import Mapping
from typing import Any

from openai import AsyncOpenAI, OpenAIError
from pydantic import ValidationError

from app.application.reader import ReaderUnavailableError, ReadingRequest
from app.domain.understanding import ReplyUnderstanding
from app.infrastructure.ai.prompt import system_prompt, user_prompt
from app.infrastructure.ai.reading import AiReading


class OpenAICompatibleReader:
    def __init__(self, client: AsyncOpenAI, model: str, options: Mapping[str, Any]) -> None:
        self._client = client
        self._model = model
        self._options = options

    async def read(self, request: ReadingRequest) -> ReplyUnderstanding:
        try:
            completion = await self._client.chat.completions.parse(
                model=self._model,
                messages=[
                    {"role": "system", "content": system_prompt(request)},
                    {"role": "user", "content": user_prompt(request)},
                ],
                response_format=AiReading,
                **self._options,
            )
        except (OpenAIError, ValidationError) as error:
            raise ReaderUnavailableError(type(error).__name__) from error

        reading = completion.choices[0].message.parsed if completion.choices else None
        if reading is None:
            raise ReaderUnavailableError("The AI returned no reading")
        return reading.to_domain()

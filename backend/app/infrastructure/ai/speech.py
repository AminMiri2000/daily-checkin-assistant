"""Turns speech into text through any service with the OpenAI-style audio API."""

from openai import AsyncOpenAI, OpenAIError

from app.application.transcriber import TranscriberUnavailableError

_LANGUAGE = "en"
# Hints at the topic, so short answers such as "a four" are heard correctly.
_CONTEXT = "A patient answers questions about mood, pain from 0 to 10, hours of sleep and symptoms."
# The service recognises the format by the file name.
_FILE_NAMES = {"audio/webm": "speech.webm", "audio/mp4": "speech.mp4", "audio/ogg": "speech.ogg"}


class OpenAICompatibleTranscriber:
    def __init__(self, client: AsyncOpenAI, model: str) -> None:
        self._client = client
        self._model = model

    async def transcribe(self, audio: bytes, content_type: str) -> str:
        file_name = _FILE_NAMES.get(content_type)
        if file_name is None:
            raise TranscriberUnavailableError(f"Unsupported format {content_type}")
        try:
            result = await self._client.audio.transcriptions.create(
                model=self._model,
                file=(file_name, audio, content_type),
                language=_LANGUAGE,
                prompt=_CONTEXT,
                temperature=0,
            )
        except OpenAIError as error:
            raise TranscriberUnavailableError(type(error).__name__) from error
        return result.text.strip()

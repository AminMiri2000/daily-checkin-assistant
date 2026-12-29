"""Turns a short recording into text. The recording is never stored."""

from fastapi import APIRouter, HTTPException, Request, status
from pydantic import BaseModel

from app.application.transcriber import Transcriber, TranscriberUnavailableError

MAX_AUDIO_BYTES = 5_000_000  # far more than the page's limit of 30 seconds needs

router = APIRouter(prefix="/api/speech", tags=["speech"])


class SpeechStatusResponse(BaseModel):
    available: bool


class SpeechResponse(BaseModel):
    text: str


@router.get("")
async def speech_status(request: Request) -> SpeechStatusResponse:
    """Tells the page whether to record, or to use the browser's own recognition."""
    return SpeechStatusResponse(available=request.app.state.transcriber is not None)


@router.post("")
async def transcribe(request: Request) -> SpeechResponse:
    transcriber: Transcriber | None = request.app.state.transcriber
    if transcriber is None:
        raise TranscriberUnavailableError("No speech service is set up")
    audio = await _read_limited(request)
    content_type = request.headers.get("content-type", "").split(";")[0].strip().lower()
    return SpeechResponse(text=await transcriber.transcribe(audio, content_type))


async def _read_limited(request: Request) -> bytes:
    """Stop reading as soon as the recording is too large, instead of after all of it."""
    audio = bytearray()
    async for chunk in request.stream():
        audio += chunk
        if len(audio) > MAX_AUDIO_BYTES:
            raise HTTPException(status.HTTP_413_CONTENT_TOO_LARGE, "The recording is too long")
    if not audio:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "The recording is empty")
    return bytes(audio)

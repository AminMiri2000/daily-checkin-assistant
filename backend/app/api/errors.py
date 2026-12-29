"""Turns errors from the application into web responses, in one place."""

from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse

from app.application.reader import ReaderUnavailableError
from app.application.store import CheckInNotFoundError, ConflictError
from app.application.transcriber import TranscriberUnavailableError
from app.domain.flow import InvalidMoveError

_RESPONSES: dict[type[Exception], tuple[int, str]] = {
    CheckInNotFoundError: (status.HTTP_404_NOT_FOUND, "This check-in does not exist"),
    ConflictError: (status.HTTP_409_CONFLICT, "Another reply was saved first"),
    InvalidMoveError: (status.HTTP_409_CONFLICT, "This check-in cannot take a reply now"),
    ReaderUnavailableError: (
        status.HTTP_503_SERVICE_UNAVAILABLE,
        "Written replies cannot be read right now. Use the buttons",
    ),
    TranscriberUnavailableError: (
        status.HTTP_503_SERVICE_UNAVAILABLE,
        "Speech cannot be turned into text right now",
    ),
}


def add_error_handlers(app: FastAPI) -> None:
    async def respond(_: Request, error: Exception) -> JSONResponse:
        code, detail = _RESPONSES[type(error)]
        return JSONResponse({"detail": detail}, status_code=code)

    for error_type in _RESPONSES:
        app.add_exception_handler(error_type, respond)

"""The web addresses the chat page calls."""

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Request, status

from app.api.schemas import CheckInResponse, ReplyRequest, StartRequest
from app.application.service import CheckInService

router = APIRouter(prefix="/api/check-ins", tags=["check-ins"])


def _service(request: Request) -> CheckInService:
    service: CheckInService = request.app.state.service
    return service


Service = Annotated[CheckInService, Depends(_service)]


@router.post("", status_code=status.HTTP_201_CREATED)
async def start_check_in(
    request: Request, service: Service, body: StartRequest | None = None
) -> CheckInResponse:
    stored = await service.start(body.patient_id if body else None)
    return CheckInResponse.build(stored, request.app.state.questions)


@router.get("/{check_in_id}")
async def get_check_in(check_in_id: UUID, request: Request, service: Service) -> CheckInResponse:
    return CheckInResponse.build(await service.get(check_in_id), request.app.state.questions)


@router.post("/{check_in_id}/replies")
async def send_reply(
    check_in_id: UUID, reply: ReplyRequest, request: Request, service: Service
) -> CheckInResponse:
    stored = await service.reply(check_in_id, reply.id, reply.text, reply.mode, reply.change_key)
    return CheckInResponse.build(stored, request.app.state.questions)

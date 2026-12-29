"""Health checks used by Docker and by load balancers."""

from fastapi import APIRouter, HTTPException, Request, status
from pydantic import BaseModel

from app.infrastructure.database.engine import is_reachable

router = APIRouter(prefix="/api/health", tags=["health"])


class HealthResponse(BaseModel):
    status: str = "ok"


@router.get("/live")
async def live() -> HealthResponse:
    """The process is running."""
    return HealthResponse()


@router.get("/ready")
async def ready(request: Request) -> HealthResponse:
    """The process can also reach the database, so it can take traffic."""
    if not await is_reachable(request.app.state.engine):
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "Database is not reachable")
    return HealthResponse()

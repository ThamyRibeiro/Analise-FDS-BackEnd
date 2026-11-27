from fastapi import APIRouter, Request, status
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncEngine

from app.modules.health.schemas import HealthResponse, ReadinessResponse
from app.shared.config import Settings
from app.shared.errors import AppError

router = APIRouter(tags=["health"])


@router.get(
    "/health",
    response_model=HealthResponse,
    status_code=status.HTTP_200_OK,
    summary="Verifica a disponibilidade da API",
)
def health(request: Request) -> HealthResponse:
    settings: Settings = request.app.state.settings
    return HealthResponse(service="fds-validator-api", version=settings.app_version)


@router.get(
    "/health/ready",
    response_model=ReadinessResponse,
    status_code=status.HTTP_200_OK,
    summary="Verifica se a API e o banco estão prontos para receber tráfego",
)
async def readiness(request: Request) -> ReadinessResponse:
    engine: AsyncEngine = request.app.state.engine
    try:
        async with engine.connect() as connection:
            await connection.execute(text("SELECT 1"))
    except (SQLAlchemyError, OSError) as exc:
        raise AppError(
            code="SERVICE_NOT_READY",
            message="O serviço ainda não está pronto para receber tráfego.",
            status_code=503,
        ) from exc
    return ReadinessResponse()

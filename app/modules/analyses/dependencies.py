from collections.abc import AsyncIterator
from typing import Annotated

from fastapi import Depends, Request

from app.modules.auth.dependencies import AuthenticatedUserDependency
from app.modules.auth.domain import AuthenticatedUser
from app.shared.errors import AppError
from app.shared.rate_limit import ConcurrencyLimiter, InMemoryRateLimiter


async def enforce_analysis_limits(
    request: Request,
    authenticated_user: AuthenticatedUserDependency,
) -> AsyncIterator[AuthenticatedUser]:
    rate_limiter: InMemoryRateLimiter = request.app.state.analysis_rate_limiter
    rate_limiter.check(str(authenticated_user.id))

    concurrency_limiter: ConcurrencyLimiter = request.app.state.analysis_concurrency_limiter
    if not concurrency_limiter.acquire():
        raise AppError(
            code="ANALYSIS_CAPACITY_EXCEEDED",
            message="A capacidade de análise está ocupada. Tente novamente em instantes.",
            status_code=503,
        )
    try:
        yield authenticated_user
    finally:
        concurrency_limiter.release()


type AnalysisAccessDependency = Annotated[AuthenticatedUser, Depends(enforce_analysis_limits)]

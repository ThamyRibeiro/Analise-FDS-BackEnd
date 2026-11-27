from typing import Annotated

from fastapi import Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.auth.domain import (
    AuthenticatedUser,
    TokenClaims,
    TokenConfigurationError,
    TokenValidationError,
)
from app.modules.auth.password import PasswordService
from app.modules.auth.repository import UserRepository
from app.modules.auth.service import AuthService
from app.modules.auth.tokens import TokenService
from app.shared.config import Settings
from app.shared.database import get_session
from app.shared.errors import AppError
from app.shared.rate_limit import InMemoryRateLimiter

type SessionDependency = Annotated[AsyncSession, Depends(get_session)]


def get_auth_service(request: Request, session: SessionDependency) -> AuthService:
    password_service: PasswordService = request.app.state.password_service
    settings: Settings = request.app.state.settings
    return AuthService(
        UserRepository(session),
        password_service,
        TokenService(settings),
    )


def enforce_auth_rate_limit(request: Request, operation: str) -> None:
    limiter: InMemoryRateLimiter = request.app.state.auth_rate_limiter
    client_host = request.client.host if request.client else "unknown"
    limiter.check(f"{operation}:{client_host}")


def token_configuration_error() -> AppError:
    return AppError(
        code="AUTH_NOT_CONFIGURED",
        message="A autenticação não está configurada.",
        status_code=503,
    )


def invalid_authentication_error() -> AppError:
    return AppError(
        code="INVALID_AUTHENTICATION",
        message="Autenticação ausente ou inválida.",
        status_code=401,
    )


def validate_csrf_origin(request: Request) -> None:
    settings: Settings = request.app.state.settings
    origin = request.headers.get("origin")
    if request.method in {"POST", "PUT", "PATCH", "DELETE"} and (
        origin is not None and not settings.cors_allow_all and origin not in settings.cors_origins
    ):
        raise AppError(
            code="CSRF_ORIGIN_REJECTED",
            message="A origem da requisição não é permitida.",
            status_code=403,
        )


def decode_cookie_token(request: Request) -> TokenClaims:
    validate_csrf_origin(request)
    settings: Settings = request.app.state.settings
    token = request.cookies.get(settings.access_token_cookie_name)
    if token is None:
        raise invalid_authentication_error()
    try:
        return TokenService(settings).decode(token)
    except TokenConfigurationError as exc:
        raise token_configuration_error() from exc
    except TokenValidationError as exc:
        raise invalid_authentication_error() from exc


type TokenClaimsDependency = Annotated[TokenClaims, Depends(decode_cookie_token)]


async def get_authenticated_user(
    claims: TokenClaimsDependency,
    session: SessionDependency,
) -> AuthenticatedUser:
    user = await UserRepository(session).get_by_id(claims.subject)
    if user is None or user.status != "active":
        raise invalid_authentication_error()
    return AuthenticatedUser(id=user.id, email=user.email)


type AuthenticatedUserDependency = Annotated[AuthenticatedUser, Depends(get_authenticated_user)]

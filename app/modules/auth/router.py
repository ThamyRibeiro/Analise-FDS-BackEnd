from fastapi import APIRouter, Request, Response, status

from app.modules.auth.dependencies import (
    AuthenticatedUserDependency,
    SessionDependency,
    enforce_auth_rate_limit,
    get_auth_service,
    token_configuration_error,
    validate_csrf_origin,
)
from app.modules.auth.domain import (
    DuplicateUserError,
    InvalidCredentialsError,
    TokenConfigurationError,
)
from app.modules.auth.schemas import CredentialsRequest, LoginResponse, UserResponse
from app.modules.auth.service import AuthService
from app.shared.config import Settings
from app.shared.errors import AppError

router = APIRouter(prefix="/auth", tags=["auth"])


@router.get(
    "/me",
    response_model=UserResponse,
    status_code=status.HTTP_200_OK,
    summary="Retorna o usuário autenticado",
)
async def current_user(
    authenticated_user: AuthenticatedUserDependency,
) -> UserResponse:
    return UserResponse.model_validate(authenticated_user)


@router.get(
    "/users",
    response_model=list[UserResponse],
    status_code=status.HTTP_200_OK,
    summary="Lista os usuários cadastrados",
)
async def list_users(
    request: Request,
    session: SessionDependency,
    _authenticated_user: AuthenticatedUserDependency,
) -> list[UserResponse]:
    service = get_auth_service(request, session)
    users = await service.list_users()
    return [UserResponse.model_validate(user) for user in users]


@router.post(
    "/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Cadastra um usuário",
)
async def register(
    payload: CredentialsRequest,
    request: Request,
    session: SessionDependency,
) -> UserResponse:
    enforce_auth_rate_limit(request, "register")
    service = get_auth_service(request, session)
    try:
        user = await service.register(email=str(payload.email), password=payload.password)
    except DuplicateUserError as exc:
        raise AppError(
            code="REGISTRATION_UNAVAILABLE",
            message="Não foi possível realizar o cadastro.",
            status_code=409,
        ) from exc
    return UserResponse.model_validate(user)


@router.post(
    "/login",
    response_model=LoginResponse,
    status_code=status.HTTP_200_OK,
    summary="Autentica um usuário",
)
async def login(
    payload: CredentialsRequest,
    request: Request,
    response: Response,
    session: SessionDependency,
) -> LoginResponse:
    enforce_auth_rate_limit(request, "login")
    service: AuthService = get_auth_service(request, session)
    try:
        user, token = await service.login(email=str(payload.email), password=payload.password)
    except InvalidCredentialsError as exc:
        raise AppError(
            code="INVALID_CREDENTIALS",
            message="E-mail ou senha inválidos.",
            status_code=401,
        ) from exc
    except TokenConfigurationError as exc:
        raise token_configuration_error() from exc

    settings: Settings = request.app.state.settings
    response.set_cookie(
        key=settings.access_token_cookie_name,
        value=token.value,
        max_age=token.expires_in,
        httponly=True,
        secure=settings.cookie_secure,
        samesite=settings.cookie_samesite,
        path="/",
    )
    return LoginResponse(expires_in=token.expires_in, user=UserResponse.model_validate(user))


@router.post(
    "/logout",
    status_code=status.HTTP_204_NO_CONTENT,
    response_class=Response,
    summary="Encerra a sessão no navegador",
)
def logout(request: Request, response: Response) -> Response:
    validate_csrf_origin(request)
    settings: Settings = request.app.state.settings
    response.delete_cookie(
        key=settings.access_token_cookie_name,
        path="/",
        secure=settings.cookie_secure,
        httponly=True,
        samesite=settings.cookie_samesite,
    )
    response.status_code = status.HTTP_204_NO_CONTENT
    return response

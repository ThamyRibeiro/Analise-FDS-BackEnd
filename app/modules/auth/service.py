from app.modules.auth.domain import (
    AuthenticatedUser,
    InvalidCredentialsError,
    IssuedAccessToken,
)
from app.modules.auth.password import PasswordService
from app.modules.auth.repository import UserRepository
from app.modules.auth.tokens import TokenService


def normalize_email(email: str) -> str:
    return email.strip().casefold()


class AuthService:
    def __init__(
        self,
        repository: UserRepository,
        password_service: PasswordService,
        token_service: TokenService,
    ) -> None:
        self._repository = repository
        self._password_service = password_service
        self._token_service = token_service

    async def register(self, *, email: str, password: str) -> AuthenticatedUser:
        normalized_email = normalize_email(email)
        user = await self._repository.create(
            email=normalized_email,
            password_hash=self._password_service.hash(password),
        )
        return AuthenticatedUser(id=user.id, email=user.email)

    async def login(
        self, *, email: str, password: str
    ) -> tuple[AuthenticatedUser, IssuedAccessToken]:
        user = await self._repository.get_by_email(normalize_email(email))
        if user is None:
            self._password_service.verify_dummy(password)
            raise InvalidCredentialsError
        if not self._password_service.verify(password, user.password_hash):
            raise InvalidCredentialsError
        if user.status != "active":
            raise InvalidCredentialsError
        safe_user = AuthenticatedUser(id=user.id, email=user.email)
        return safe_user, self._token_service.issue(user.id)

    async def list_users(self) -> list[AuthenticatedUser]:
        users = await self._repository.list_all()
        return [AuthenticatedUser(id=user.id, email=user.email) for user in users]

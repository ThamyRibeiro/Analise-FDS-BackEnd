from dataclasses import dataclass
from uuid import UUID


class DuplicateUserError(Exception):
    pass


class InvalidCredentialsError(Exception):
    pass


class TokenConfigurationError(Exception):
    pass


class TokenValidationError(Exception):
    pass


@dataclass(frozen=True, slots=True)
class AuthenticatedUser:
    id: UUID
    email: str


@dataclass(frozen=True, slots=True)
class IssuedAccessToken:
    value: str
    expires_in: int


@dataclass(frozen=True, slots=True)
class TokenClaims:
    subject: UUID
    token_id: UUID

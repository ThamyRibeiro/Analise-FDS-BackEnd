from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any
from uuid import UUID, uuid4

import jwt

from app.modules.auth.domain import (
    IssuedAccessToken,
    TokenClaims,
    TokenConfigurationError,
    TokenValidationError,
)
from app.shared.config import Settings


class TokenService:
    algorithm = "RS256"
    required_claims = ("sub", "jti", "iss", "aud", "iat", "nbf", "exp")

    def __init__(self, settings: Settings) -> None:
        self._issuer = settings.jwt_issuer
        self._audience = settings.jwt_audience
        self._expires_in = settings.access_token_expire_seconds
        self._private_key_path = settings.jwt_private_key_path
        self._public_key_path = settings.jwt_public_key_path

    @staticmethod
    def _read_key(path: Path) -> str:
        try:
            return path.read_text(encoding="utf-8")
        except OSError as exc:
            raise TokenConfigurationError from exc

    def issue(self, user_id: UUID, *, now: datetime | None = None) -> IssuedAccessToken:
        issued_at = now or datetime.now(UTC)
        expires_at = issued_at + timedelta(seconds=self._expires_in)
        payload: dict[str, Any] = {
            "sub": str(user_id),
            "jti": str(uuid4()),
            "iss": self._issuer,
            "aud": self._audience,
            "iat": issued_at,
            "nbf": issued_at,
            "exp": expires_at,
        }
        value = jwt.encode(
            payload,
            self._read_key(self._private_key_path),
            algorithm=self.algorithm,
        )
        return IssuedAccessToken(value=value, expires_in=self._expires_in)

    def decode(self, token: str) -> TokenClaims:
        try:
            payload = jwt.decode(
                token,
                self._read_key(self._public_key_path),
                algorithms=[self.algorithm],
                audience=self._audience,
                issuer=self._issuer,
                options={"require": list(self.required_claims)},
            )
            return TokenClaims(
                subject=UUID(payload["sub"]),
                token_id=UUID(payload["jti"]),
            )
        except (jwt.InvalidTokenError, KeyError, TypeError, ValueError) as exc:
            raise TokenValidationError from exc

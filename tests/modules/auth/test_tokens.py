from datetime import UTC, datetime, timedelta
from pathlib import Path
from uuid import uuid4

import jwt
import pytest
from app.modules.auth.domain import TokenConfigurationError, TokenValidationError
from app.modules.auth.tokens import TokenService
from app.shared.config import Settings


def test_issues_and_decodes_required_rs256_claims(settings: Settings) -> None:
    service = TokenService(settings)
    user_id = uuid4()
    now = datetime.now(UTC)

    issued = service.issue(user_id, now=now)
    decoded = service.decode(issued.value)
    header = jwt.get_unverified_header(issued.value)

    assert issued.expires_in == 604800
    assert decoded.subject == user_id
    assert header["alg"] == "RS256"


def test_rejects_expired_token(settings: Settings) -> None:
    service = TokenService(settings)
    expired = service.issue(uuid4(), now=datetime.now(UTC) - timedelta(days=8))

    with pytest.raises(TokenValidationError):
        service.decode(expired.value)


def test_rejects_tampered_token(settings: Settings) -> None:
    service = TokenService(settings)
    token = service.issue(uuid4()).value
    header, payload, signature = token.split(".")
    replacement = "a" if signature[0] != "a" else "b"
    tampered = ".".join((header, payload, replacement + signature[1:]))

    with pytest.raises(TokenValidationError):
        service.decode(tampered)


def test_reports_missing_key_as_configuration_error(settings: Settings) -> None:
    missing_settings = settings.model_copy(
        update={"jwt_private_key_path": Path("missing-private-key.pem")}
    )

    with pytest.raises(TokenConfigurationError):
        TokenService(missing_settings).issue(uuid4())

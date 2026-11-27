from collections.abc import Callable
from typing import cast

import pytest
from app.main import create_app
from app.shared.config import Settings
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import ValidationError


def test_docs_can_be_disabled() -> None:
    app = create_app(Settings(_env_file=None, environment="test", docs_enabled=False))

    assert app.docs_url is None
    assert app.redoc_url is None
    assert app.openapi_url is None


def test_cors_requires_explicit_origin() -> None:
    with pytest.raises(ValidationError):
        Settings(_env_file=None, environment="test", cors_origins=["*"])


def test_samesite_none_requires_secure_cookie() -> None:
    with pytest.raises(ValidationError):
        Settings(
            _env_file=None,
            environment="test",
            cookie_samesite="none",
            cookie_secure=False,
        )


def test_production_requires_secure_cookie() -> None:
    with pytest.raises(ValidationError, match="Produção exige cookies Secure"):
        Settings(_env_file=None, environment="production", cookie_secure=False)


def test_production_adds_hsts_header() -> None:
    settings = Settings(
        _env_file=None,
        environment="production",
        cookie_secure=True,
        docs_enabled=False,
    )

    with TestClient(create_app(settings)) as client:
        response = client.get("/api/v1/health")

    assert response.headers["strict-transport-security"] == ("max-age=31536000; includeSubDomains")


@pytest.mark.parametrize(
    "factory",
    (
        lambda: Settings(
            _env_file=None,
            environment="test",
            ai_enabled=True,
            ai_endpoint="inválido",
        ),
        lambda: Settings(
            _env_file=None,
            environment="production",
            cookie_secure=True,
            ai_enabled=True,
            ai_endpoint="http://provider.example/v1/chat/completions",
            ai_model="modelo",
        ),
        lambda: Settings(
            _env_file=None,
            environment="test",
            ai_enabled=True,
            ai_endpoint="https://provider.example/v1/chat/completions",
        ),
        lambda: Settings(
            _env_file=None,
            environment="test",
            ai_enabled=True,
            ai_endpoint="https://provider.example/v1/chat/completions",
            ai_model="modelo",
        ),
        lambda: Settings(
            _env_file=None,
            environment="test",
            ai_enabled=True,
            ai_endpoint="https://provider.example/v1/chat/completions",
            ai_model="modelo",
            ai_retention_zero_confirmed=True,
        ),
        lambda: Settings(
            _env_file=None,
            environment="test",
            ai_enabled=True,
            ai_endpoint="https://provider.example/v1/chat/completions",
            ai_model="modelo",
            ai_retention_zero_confirmed=True,
            ai_no_training_confirmed=True,
        ),
    ),
)
def test_ai_requires_valid_transport_and_explicit_data_policy(
    factory: Callable[[], Settings],
) -> None:
    with pytest.raises(ValidationError):
        factory()


def test_creates_ai_service_only_after_all_safety_gates_are_confirmed() -> None:
    settings = Settings(
        _env_file=None,
        environment="test",
        ai_enabled=True,
        ai_endpoint="https://provider.example/v1/chat/completions",
        ai_model="modelo",
        ai_retention_zero_confirmed=True,
        ai_no_training_confirmed=True,
        ai_data_processing_approved=True,
        ai_input_cost_per_million_tokens=1,
        ai_output_cost_per_million_tokens=2,
    )

    with TestClient(create_app(settings)) as client:
        app = cast(FastAPI, client.app)
        assert app.state.settings.ai_enabled is True

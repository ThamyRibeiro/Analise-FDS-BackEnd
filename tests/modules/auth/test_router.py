import asyncio
from pathlib import Path
from typing import cast

from app.main import create_app
from app.modules.auth.models import User
from app.shared.config import Settings
from app.shared.database import SessionFactory
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import select


async def load_user(client: TestClient, email: str) -> User:
    app = cast(FastAPI, client.app)
    session_factory: SessionFactory = app.state.session_factory
    async with session_factory() as session:
        result = await session.execute(select(User).where(User.email == email))
        return result.scalar_one()


def test_registers_user_with_normalized_email_and_hash(client: TestClient) -> None:
    response = client.post(
        "/api/v1/auth/register",
        json={"email": "User@Example.COM", "password": "abc123"},
    )

    assert response.status_code == 201
    assert response.json()["email"] == "user@example.com"
    assert "password" not in response.text
    user = asyncio.run(load_user(client, "user@example.com"))
    assert user.password_hash.startswith("$argon2id$")
    assert user.password_hash != "abc123"


def test_rejects_duplicate_registration_generically(client: TestClient) -> None:
    payload = {"email": "user@example.com", "password": "abc123"}
    assert client.post("/api/v1/auth/register", json=payload).status_code == 201

    response = client.post("/api/v1/auth/register", json=payload)

    assert response.status_code == 409
    assert response.json() == {
        "error": {
            "code": "REGISTRATION_UNAVAILABLE",
            "message": "Não foi possível realizar o cadastro.",
            "details": {},
        }
    }


def test_logs_in_and_sets_httponly_cookie(client: TestClient) -> None:
    payload = {"email": "user@example.com", "password": "abc123"}
    registered = client.post("/api/v1/auth/register", json=payload)

    response = client.post("/api/v1/auth/login", json=payload)

    assert response.status_code == 200
    assert response.json() == {
        "expires_in": 604800,
        "user": {"id": registered.json()["id"], "email": "user@example.com"},
    }
    cookie = response.headers["set-cookie"]
    assert "fds_access_token=" in cookie
    assert "HttpOnly" in cookie
    assert "Max-Age=604800" in cookie
    assert "SameSite=lax" in cookie


def test_login_failure_does_not_reveal_account_existence(client: TestClient) -> None:
    response_missing = client.post(
        "/api/v1/auth/login",
        json={"email": "missing@example.com", "password": "abc123"},
    )
    client.post(
        "/api/v1/auth/register",
        json={"email": "user@example.com", "password": "abc123"},
    )
    response_wrong = client.post(
        "/api/v1/auth/login",
        json={"email": "user@example.com", "password": "wrong"},
    )

    assert response_missing.status_code == response_wrong.status_code == 401
    assert response_missing.json() == response_wrong.json()
    assert response_missing.json()["error"]["code"] == "INVALID_CREDENTIALS"


def test_disabled_user_cannot_login(client: TestClient) -> None:
    payload = {"email": "user@example.com", "password": "abc123"}
    client.post("/api/v1/auth/register", json=payload)

    async def disable_user() -> None:
        app = cast(FastAPI, client.app)
        session_factory: SessionFactory = app.state.session_factory
        async with session_factory() as session:
            user = (await session.execute(select(User))).scalar_one()
            user.status = "disabled"
            await session.commit()

    asyncio.run(disable_user())

    response = client.post("/api/v1/auth/login", json=payload)

    assert response.status_code == 401
    assert response.json()["error"]["code"] == "INVALID_CREDENTIALS"


def test_login_reports_missing_private_key(client: TestClient) -> None:
    payload = {"email": "user@example.com", "password": "abc123"}
    client.post("/api/v1/auth/register", json=payload)
    app = cast(FastAPI, client.app)
    settings: Settings = app.state.settings
    app.state.settings = settings.model_copy(
        update={"jwt_private_key_path": Path("missing-private-key.pem")}
    )

    response = client.post("/api/v1/auth/login", json=payload)

    assert response.status_code == 503
    assert response.json()["error"]["code"] == "AUTH_NOT_CONFIGURED"


def test_rejects_invalid_registration_without_echoing_password(client: TestClient) -> None:
    response = client.post(
        "/api/v1/auth/register",
        json={"email": "invalid", "password": "secret-invalid-value"},
    )

    assert response.status_code == 422
    assert "secret-invalid-value" not in response.text


def test_lists_users_only_for_authenticated_requests(client: TestClient) -> None:
    first = {"email": "first@example.com", "password": "abc123"}
    second = {"email": "second@example.com", "password": "abc123"}
    first_response = client.post("/api/v1/auth/register", json=first)
    second_response = client.post("/api/v1/auth/register", json=second)

    unauthenticated = client.get("/api/v1/auth/users")
    assert unauthenticated.status_code == 401

    client.post("/api/v1/auth/login", json=first)
    authenticated = client.get("/api/v1/auth/users")

    assert authenticated.status_code == 200
    assert authenticated.json() == [
        {"id": first_response.json()["id"], "email": "first@example.com"},
        {"id": second_response.json()["id"], "email": "second@example.com"},
    ]
    assert "password" not in authenticated.text


def test_returns_current_authenticated_user(client: TestClient) -> None:
    payload = {"email": "user@example.com", "password": "abc123"}
    registered = client.post("/api/v1/auth/register", json=payload)

    unauthenticated = client.get("/api/v1/auth/me")
    assert unauthenticated.status_code == 401

    client.post("/api/v1/auth/login", json=payload)
    authenticated = client.get("/api/v1/auth/me")

    assert authenticated.status_code == 200
    assert authenticated.json() == registered.json()
    assert "password" not in authenticated.text


def test_logout_expires_cookie_and_is_idempotent(client: TestClient) -> None:
    payload = {"email": "user@example.com", "password": "abc123"}
    client.post("/api/v1/auth/register", json=payload)
    client.post("/api/v1/auth/login", json=payload)
    assert client.get("/api/v1/auth/me").status_code == 200

    response = client.post("/api/v1/auth/logout")

    assert response.status_code == 204
    assert response.content == b""
    cookie = response.headers["set-cookie"]
    assert "fds_access_token=" in cookie
    assert "Max-Age=0" in cookie
    assert "HttpOnly" in cookie
    assert "SameSite=lax" in cookie
    assert client.get("/api/v1/auth/me").status_code == 401
    assert client.post("/api/v1/auth/logout").status_code == 204


def test_logout_rejects_untrusted_origin_without_expiring_cookie(
    client: TestClient,
) -> None:
    payload = {"email": "user@example.com", "password": "abc123"}
    client.post("/api/v1/auth/register", json=payload)
    client.post("/api/v1/auth/login", json=payload)

    response = client.post(
        "/api/v1/auth/logout",
        headers={"Origin": "https://untrusted.example"},
    )

    assert response.status_code == 403
    assert response.json()["error"]["code"] == "CSRF_ORIGIN_REJECTED"
    assert client.get("/api/v1/auth/me").status_code == 200


def test_openapi_documents_auth_routes(client: TestClient) -> None:
    paths = client.get("/openapi.json").json()["paths"]

    assert "/api/v1/auth/register" in paths
    assert "/api/v1/auth/login" in paths
    assert "/api/v1/auth/users" in paths
    assert "/api/v1/auth/me" in paths
    assert "/api/v1/auth/logout" in paths
    assert "/api/v1/auth/password" not in paths


def test_cors_allows_configured_frontend_origin(client: TestClient) -> None:
    response = client.options(
        "/api/v1/auth/login",
        headers={
            "Origin": "http://localhost:3000",
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "content-type",
        },
    )

    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == "http://localhost:3000"
    assert response.headers["access-control-allow-credentials"] == "true"


def test_cors_rejects_unconfigured_origin(client: TestClient) -> None:
    response = client.options(
        "/api/v1/auth/login",
        headers={
            "Origin": "https://untrusted.example",
            "Access-Control-Request-Method": "POST",
        },
    )

    assert response.status_code == 400
    assert "access-control-allow-origin" not in response.headers


def test_cors_allow_all_reflects_credentialed_origin(
    client: TestClient,
) -> None:
    app = cast(FastAPI, client.app)
    settings: Settings = app.state.settings
    app.state.settings = settings.model_copy(update={"cors_allow_all": True})

    with TestClient(create_app(app.state.settings)) as open_client:
        response = open_client.options(
            "/api/v1/auth/login",
            headers={
                "Origin": "http://localhost:3001",
                "Access-Control-Request-Method": "POST",
                "Access-Control-Request-Headers": "content-type",
            },
        )

    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == "http://localhost:3001"
    assert response.headers["access-control-allow-credentials"] == "true"

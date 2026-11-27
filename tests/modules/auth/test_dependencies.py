import asyncio
from pathlib import Path
from typing import Annotated, cast

from app.modules.auth.dependencies import get_authenticated_user
from app.modules.auth.domain import AuthenticatedUser
from app.modules.auth.models import User
from app.shared.config import Settings
from app.shared.database import SessionFactory
from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import select

type UserDependency = Annotated[AuthenticatedUser, Depends(get_authenticated_user)]


def add_protected_test_route(client: TestClient) -> FastAPI:
    app = cast(FastAPI, client.app)

    @app.get("/test-protected")
    def protected(user: UserDependency) -> dict[str, str]:
        return {"subject": str(user.id)}

    return app


def add_protected_post_route(client: TestClient) -> FastAPI:
    app = cast(FastAPI, client.app)

    @app.post("/test-protected-post")
    def protected_post(user: UserDependency) -> dict[str, str]:
        return {"subject": str(user.id)}

    return app


def test_cookie_dependency_accepts_valid_token(client: TestClient) -> None:
    add_protected_test_route(client)
    payload = {"email": "user@example.com", "password": "abc123"}
    registered = client.post("/api/v1/auth/register", json=payload)
    client.post("/api/v1/auth/login", json=payload)

    response = client.get("/test-protected")

    assert response.status_code == 200
    assert response.json() == {"subject": registered.json()["id"]}


def test_cookie_dependency_rejects_missing_or_invalid_token(client: TestClient) -> None:
    app = add_protected_test_route(client)

    missing = client.get("/test-protected")
    client.cookies.set(app.state.settings.access_token_cookie_name, "invalid-token")
    invalid = client.get("/test-protected")

    assert missing.status_code == invalid.status_code == 401
    assert missing.json() == invalid.json()


def test_cookie_dependency_rejects_untrusted_origin_on_state_changing_request(
    client: TestClient,
) -> None:
    add_protected_post_route(client)
    payload = {"email": "user@example.com", "password": "abc123"}
    client.post("/api/v1/auth/register", json=payload)
    client.post("/api/v1/auth/login", json=payload)

    rejected = client.post(
        "/test-protected-post",
        headers={"Origin": "https://untrusted.example"},
    )
    accepted = client.post(
        "/test-protected-post",
        headers={"Origin": "http://localhost:3000"},
    )

    assert rejected.status_code == 403
    assert rejected.json()["error"]["code"] == "CSRF_ORIGIN_REJECTED"
    assert accepted.status_code == 200


def test_cookie_dependency_accepts_any_http_origin_when_enabled(
    client: TestClient,
) -> None:
    add_protected_post_route(client)
    payload = {"email": "user@example.com", "password": "abc123"}
    client.post("/api/v1/auth/register", json=payload)
    client.post("/api/v1/auth/login", json=payload)
    app = cast(FastAPI, client.app)
    settings: Settings = app.state.settings
    app.state.settings = settings.model_copy(update={"cors_allow_all": True})

    response = client.post(
        "/test-protected-post",
        headers={"Origin": "https://preview-name.vercel.app"},
    )

    assert response.status_code == 200


def test_cookie_dependency_reports_missing_public_key(client: TestClient) -> None:
    app = add_protected_test_route(client)
    payload = {"email": "user@example.com", "password": "abc123"}
    client.post("/api/v1/auth/register", json=payload)
    client.post("/api/v1/auth/login", json=payload)
    settings: Settings = app.state.settings
    app.state.settings = settings.model_copy(
        update={"jwt_public_key_path": Path("missing-public-key.pem")}
    )

    response = client.get("/test-protected")

    assert response.status_code == 503
    assert response.json()["error"]["code"] == "AUTH_NOT_CONFIGURED"


def test_cookie_dependency_rejects_disabled_user(client: TestClient) -> None:
    app = add_protected_test_route(client)
    payload = {"email": "user@example.com", "password": "abc123"}
    client.post("/api/v1/auth/register", json=payload)
    client.post("/api/v1/auth/login", json=payload)

    async def disable_user() -> None:
        session_factory: SessionFactory = app.state.session_factory
        async with session_factory() as session:
            user = (await session.execute(select(User))).scalar_one()
            user.status = "disabled"
            await session.commit()

    asyncio.run(disable_user())

    response = client.get("/test-protected")

    assert response.status_code == 401

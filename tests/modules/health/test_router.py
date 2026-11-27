import logging
from typing import Any, cast

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy.exc import SQLAlchemyError


def test_health_returns_service_status(client: TestClient) -> None:
    response = client.get("/api/v1/health")

    assert response.status_code == 200
    assert response.json() == {
        "status": "ok",
        "service": "fds-validator-api",
        "version": "test-version",
    }
    assert response.headers["cache-control"] == "no-store"
    assert response.headers["x-content-type-options"] == "nosniff"
    assert response.headers["x-frame-options"] == "DENY"
    assert response.headers["x-request-id"]


def test_readiness_checks_database(client: TestClient) -> None:
    response = client.get("/api/v1/health/ready")

    assert response.status_code == 200
    assert response.json() == {"status": "ready", "database": "ok"}


def test_readiness_reports_database_failure(client: TestClient) -> None:
    class FailingConnectionContext:
        async def __aenter__(self) -> None:
            raise SQLAlchemyError("database unavailable")

        async def __aexit__(self, *args: object) -> None:
            return None

    class FailingEngine:
        def connect(self) -> FailingConnectionContext:
            return FailingConnectionContext()

    app = cast(FastAPI, client.app)
    original_engine = app.state.engine
    app.state.engine = cast(Any, FailingEngine())
    try:
        response = client.get("/api/v1/health/ready")
    finally:
        app.state.engine = original_engine

    assert response.status_code == 503
    assert response.json()["error"]["code"] == "SERVICE_NOT_READY"


def test_openapi_documents_health_endpoint(client: TestClient) -> None:
    response = client.get("/openapi.json")

    assert response.status_code == 200
    assert "/api/v1/health" in response.json()["paths"]
    assert "/api/v1/health/ready" in response.json()["paths"]


def test_metrics_do_not_log_unmatched_request_path(
    client: TestClient,
    caplog: pytest.LogCaptureFixture,
) -> None:
    marker = "confidential-path-marker"

    with caplog.at_level(logging.INFO, logger="fds.http"):
        response = client.get(f"/{marker}")

    application_records = [record for record in caplog.records if record.name == "fds.http"]
    assert response.status_code == 404
    assert len(application_records) == 1
    assert application_records[0].__dict__["path"] == "unmatched"
    assert marker not in str(application_records[0].__dict__)

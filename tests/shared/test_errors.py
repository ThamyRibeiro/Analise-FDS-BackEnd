from app.shared.errors import AppError, register_exception_handlers
from fastapi import FastAPI
from fastapi.testclient import TestClient


def test_app_error_has_standardized_public_response() -> None:
    app = FastAPI()
    register_exception_handlers(app)

    @app.get("/failure")
    def failure() -> None:
        raise AppError(
            code="EXPECTED_FAILURE",
            message="Falha esperada.",
            status_code=422,
            details={"field": "file"},
        )

    with TestClient(app) as client:
        response = client.get("/failure")

    assert response.status_code == 422
    assert response.json() == {
        "error": {
            "code": "EXPECTED_FAILURE",
            "message": "Falha esperada.",
            "details": {"field": "file"},
        }
    }


def test_validation_error_does_not_echo_invalid_input() -> None:
    app = FastAPI()
    register_exception_handlers(app)

    @app.get("/number")
    def number(value: int) -> dict[str, int]:
        return {"value": value}

    with TestClient(app) as client:
        response = client.get("/number", params={"value": "sensitive-invalid-value"})

    assert response.status_code == 422
    assert response.json() == {
        "error": {
            "code": "INVALID_REQUEST",
            "message": "A requisição contém dados inválidos.",
            "details": {
                "errors": [
                    {
                        "location": ["query", "value"],
                        "type": "int_parsing",
                    }
                ]
            },
        }
    }
    assert "sensitive-invalid-value" not in response.text


def test_http_error_has_standardized_public_response() -> None:
    app = FastAPI()
    register_exception_handlers(app)

    with TestClient(app) as client:
        response = client.get("/missing")

    assert response.status_code == 404
    assert response.json() == {
        "error": {
            "code": "HTTP_ERROR",
            "message": "Not Found",
            "details": {},
        }
    }


def test_unexpected_error_hides_internal_details() -> None:
    app = FastAPI()
    register_exception_handlers(app)

    @app.get("/failure")
    def failure() -> None:
        raise ValueError("sensitive internal details")

    with TestClient(app, raise_server_exceptions=False) as client:
        response = client.get("/failure")

    assert response.status_code == 500
    assert response.json() == {
        "error": {
            "code": "INTERNAL_ERROR",
            "message": "Ocorreu um erro interno inesperado.",
            "details": {},
        }
    }
    assert "sensitive internal details" not in response.text

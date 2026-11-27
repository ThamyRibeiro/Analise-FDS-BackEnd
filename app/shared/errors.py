from typing import Any, cast

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from starlette.exceptions import HTTPException as StarletteHttpException


class ErrorBody(BaseModel):
    code: str
    message: str
    details: dict[str, Any] = Field(default_factory=dict)


class ErrorResponse(BaseModel):
    error: ErrorBody


class AppError(Exception):
    def __init__(
        self,
        *,
        code: str,
        message: str,
        status_code: int,
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.status_code = status_code
        self.details = details or {}


async def app_error_handler(_request: Request, exc: Exception) -> JSONResponse:
    app_error = cast(AppError, exc)
    response = ErrorResponse(
        error=ErrorBody(
            code=app_error.code,
            message=app_error.message,
            details=app_error.details,
        )
    )
    return JSONResponse(
        status_code=app_error.status_code,
        content=response.model_dump(mode="json"),
    )


async def validation_error_handler(_request: Request, exc: Exception) -> JSONResponse:
    validation_error = cast(RequestValidationError, exc)
    safe_errors = [
        {"location": list(error["loc"]), "type": error["type"]}
        for error in validation_error.errors()
    ]
    response = ErrorResponse(
        error=ErrorBody(
            code="INVALID_REQUEST",
            message="A requisição contém dados inválidos.",
            details={"errors": safe_errors},
        )
    )
    return JSONResponse(status_code=422, content=response.model_dump(mode="json"))


async def http_error_handler(_request: Request, exc: Exception) -> JSONResponse:
    http_error = cast(StarletteHttpException, exc)
    response = ErrorResponse(
        error=ErrorBody(
            code="HTTP_ERROR",
            message=str(http_error.detail),
        )
    )
    return JSONResponse(
        status_code=http_error.status_code,
        content=response.model_dump(mode="json"),
    )


async def unexpected_error_handler(_request: Request, _exc: Exception) -> JSONResponse:
    response = ErrorResponse(
        error=ErrorBody(
            code="INTERNAL_ERROR",
            message="Ocorreu um erro interno inesperado.",
        )
    )
    return JSONResponse(status_code=500, content=response.model_dump(mode="json"))


def register_exception_handlers(app: FastAPI) -> None:
    app.add_exception_handler(AppError, app_error_handler)
    app.add_exception_handler(RequestValidationError, validation_error_handler)
    app.add_exception_handler(StarletteHttpException, http_error_handler)
    app.add_exception_handler(Exception, unexpected_error_handler)

"""Consistent API errors: stable code, safe message, request ID.

Never exposes stack traces, database details, secrets, or internal paths.
Success responses use the envelope {"data": ...}; errors use
{"error": {"code": ..., "message": ..., "request_id": ...}}.
"""

import logging
import uuid

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from pydantic import ValidationError
from starlette.exceptions import HTTPException as StarletteHTTPException

logger = logging.getLogger("codezy.errors")


def new_request_id() -> str:
    return uuid.uuid4().hex[:12]


class ApiError(Exception):
    """Domain error with a stable machine-readable code."""

    def __init__(self, status: int, code: str, message: str):
        super().__init__(message)
        self.status = status
        self.code = code
        self.message = message


def error_body(code: str, message: str, request_id: str) -> dict:
    return {"error": {"code": code, "message": message, "request_id": request_id}}


def register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(ApiError)
    async def _api_error(request: Request, exc: ApiError) -> JSONResponse:
        request_id = getattr(request.state, "request_id", new_request_id())
        return JSONResponse(
            status_code=exc.status,
            content=error_body(exc.code, exc.message, request_id),
        )

    @app.exception_handler(StarletteHTTPException)
    async def _http_error(request: Request, exc: StarletteHTTPException) -> JSONResponse:
        request_id = getattr(request.state, "request_id", new_request_id())
        code = {
            400: "bad_request",
            401: "unauthorized",
            403: "forbidden",
            404: "not_found",
            409: "conflict",
            422: "validation_error",
            429: "rate_limited",
        }.get(exc.status_code, "error")
        message = exc.detail if isinstance(exc.detail, str) else "Request failed."
        return JSONResponse(
            status_code=exc.status_code,
            content=error_body(code, message, request_id),
        )

    @app.exception_handler(RequestValidationError)
    async def _request_validation_error(request: Request, exc: RequestValidationError) -> JSONResponse:
        # Never echo inputs, which may contain passwords, tokens, or private data.
        request_id = getattr(request.state, "request_id", new_request_id())
        return JSONResponse(status_code=422, content=error_body("validation_error", "Invalid request data.", request_id))

    @app.exception_handler(ValidationError)
    async def _validation_error(request: Request, exc: ValidationError) -> JSONResponse:
        request_id = getattr(request.state, "request_id", new_request_id())
        first = exc.errors()[0] if exc.errors() else {}
        field = ".".join(str(p) for p in first.get("loc", []) if p != "body")
        message = f"Invalid {field}: {first.get('msg', 'value')}." if field else "Invalid request data."
        return JSONResponse(
            status_code=422,
            content=error_body("validation_error", message, request_id),
        )

    @app.exception_handler(Exception)
    async def _unhandled(request: Request, exc: Exception) -> JSONResponse:
        # Log the full traceback server-side; return a safe generic message.
        logger.exception("Unhandled error on %s %s", request.method, request.url.path)
        request_id = getattr(request.state, "request_id", new_request_id())
        return JSONResponse(
            status_code=500,
            content=error_body("internal_error", "Something went wrong. Please try again later.", request_id),
        )

"""The one error shape: ``{"error": {"code": "...", "message": "..."}}``.

Every 4xx/5xx is rendered here: application errors (:class:`ApiError`),
request validation (422 ``validation_error``, messages identical to FastAPI's),
framework errors (404 ``not_found``, 405 ``method_not_allowed``,
``http_<status>`` otherwise) and unexpected exceptions (500
``internal_error``, logged with the traceback).
"""

from __future__ import annotations

import logging
from collections.abc import Iterable, Mapping
from http import HTTPStatus
from typing import Any

from django.http import Http404, HttpResponse
from rest_framework import exceptions as drf_exceptions

from app.api.renderers import dump_json
from app.errors import ApiError

logger = logging.getLogger("app.api")

Loc = tuple[str | int, ...]


class RequestValidationFailed(Exception):
    """Invalid query parameters or body; rendered as 422 ``validation_error``.

    Args:
        errors: ``(location, message)`` pairs such as
            ``(("body", "alias"), "Field required")``, in FastAPI's order.
    """

    def __init__(self, errors: Iterable[tuple[Loc, str]]) -> None:
        self.errors = list(errors)
        super().__init__(self.message)

    @property
    def message(self) -> str:
        """Join the errors like FastAPI's handler did: ``loc: msg; loc: msg``."""
        return "; ".join(
            f"{'.'.join(str(part) for part in loc)}: {msg}" for loc, msg in self.errors
        )


class HttpError(Exception):
    """A plain HTTP error (Starlette's ``HTTPException`` equivalent).

    Args:
        status_code: HTTP status.
        detail: Message; defaults to the status phrase (``Not Found``, ...).
    """

    def __init__(self, status_code: int, detail: str | None = None) -> None:
        self.status_code = status_code
        self.detail = detail or HTTPStatus(status_code).phrase
        super().__init__(self.detail)


def http_error_code(status_code: int) -> str:
    """Return the error code used for framework errors with ``status_code``."""
    return {404: "not_found", 405: "method_not_allowed"}.get(
        status_code, f"http_{status_code}"
    )


def error_response(
    status_code: int,
    code: str,
    message: str,
    headers: Mapping[str, str] | None = None,
) -> HttpResponse:
    """Return the shared error shape as an ``application/json`` response."""
    response = HttpResponse(
        dump_json({"error": {"code": code, "message": message}}),
        status=status_code,
        content_type="application/json",
    )
    for name, value in (headers or {}).items():
        response[name] = value
    return response


def http_error_response(status_code: int, detail: str | None = None) -> HttpResponse:
    """Return a framework error (404/405/...) in the shared shape."""
    error = HttpError(status_code, detail)
    return error_response(status_code, http_error_code(status_code), error.detail)


def response_for(exc: BaseException) -> HttpResponse:
    """Map any exception raised while handling a request to an error response."""
    if isinstance(exc, ApiError):
        return error_response(exc.status_code, exc.code, exc.message, exc.headers)
    if isinstance(exc, RequestValidationFailed):
        return error_response(422, "validation_error", exc.message)
    if isinstance(exc, HttpError):
        return http_error_response(exc.status_code, exc.detail)
    if isinstance(exc, Http404 | drf_exceptions.NotFound):
        return http_error_response(404)
    if isinstance(exc, drf_exceptions.MethodNotAllowed):
        return http_error_response(405)
    if isinstance(exc, drf_exceptions.APIException):
        return http_error_response(exc.status_code)
    logger.error("Unhandled exception", exc_info=exc)
    return error_response(500, "internal_error", "Internal server error")


def exception_handler(exc: Exception, context: dict[str, Any]) -> HttpResponse:
    """DRF ``EXCEPTION_HANDLER``: render every exception in the shared shape."""
    del context
    return response_for(exc)

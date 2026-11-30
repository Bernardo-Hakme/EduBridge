"""Request parsing with FastAPI's exact rules and error messages.

* Body: read as JSON when ``Content-Type`` is missing or ``application/json``
  / ``application/*+json``; any other body is kept as bytes (and then fails
  validation as "not an object"). Invalid JSON is a 422
  ``body.<position>: JSON decode error``; an undecodable body is a 400.
* Validation: query parameters first, then the body, all errors in one 422.
* Parameter values: the last occurrence of a repeated query parameter wins.
"""

from __future__ import annotations

import email.message
import json
from typing import Any

import pydantic
from django.http import HttpRequest

from app.api.exceptions import HttpError, Loc, RequestValidationFailed

MISSING: Any = object()


def pydantic_errors(
    error: pydantic.ValidationError, prefix: str
) -> list[tuple[Loc, str]]:
    """Return ``(loc, msg)`` pairs with the request part (``body``/``query``) first."""
    return [(Loc((prefix, *item["loc"])), item["msg"]) for item in error.errors()]


def read_body(request: HttpRequest) -> Any:
    """Return the decoded request body, or :data:`MISSING` if there is none.

    Raises:
        RequestValidationFailed: The body claims to be JSON but is not.
        HttpError: 400 if the body cannot be decoded at all.
    """
    raw = request.body
    if not raw:
        return MISSING
    content_type = request.headers.get("Content-Type")
    try:
        if not content_type:
            return json.loads(raw)
        message = email.message.Message()
        message["content-type"] = content_type
        if message.get_content_maintype() == "application":
            subtype = message.get_content_subtype()
            if subtype == "json" or subtype.endswith("+json"):
                return json.loads(raw)
    except json.JSONDecodeError as error:
        raise RequestValidationFailed(
            [(("body", error.pos), "JSON decode error")]
        ) from error
    except Exception as error:  # noqa: BLE001 - same catch-all as FastAPI
        raise HttpError(400, "There was an error parsing the body") from error
    return raw


def query_values(
    request: HttpRequest, model: type[pydantic.BaseModel]
) -> dict[str, str]:
    """Return the query parameters ``model`` declares (last value wins)."""
    return {
        name: request.GET[name] for name in model.model_fields if name in request.GET
    }


def validate_query(
    request: HttpRequest, model: type[pydantic.BaseModel]
) -> tuple[pydantic.BaseModel | None, list[tuple[Loc, str]]]:
    """Validate the query string against ``model``; return the value or errors."""
    try:
        return model.model_validate(query_values(request, model)), []
    except pydantic.ValidationError as error:
        return None, pydantic_errors(error, "query")


def raise_if_invalid(*error_lists: list[tuple[Loc, str]]) -> None:
    """Raise one :class:`RequestValidationFailed` with all errors, in order."""
    errors = [error for errors in error_lists for error in errors]
    if errors:
        raise RequestValidationFailed(errors)

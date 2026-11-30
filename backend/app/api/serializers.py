"""DRF serializers whose rules and messages come from ``app.schemas``.

The request and response contracts are the Pydantic models in
``app/schemas.py`` (mirrored by ``frontend/src/api/types.ts``). These
serializers plug them into DRF: validation runs the Pydantic model, so field
rules and error texts stay exactly as before, and representation is the
model's JSON dump.
"""

from __future__ import annotations

from typing import Any, ClassVar

import pydantic
from rest_framework import serializers
from rest_framework.fields import empty

from app.api.exceptions import Loc, RequestValidationFailed
from app.api.request import MISSING, pydantic_errors
from app.schemas import (
    CreateCohortRequest,
    CreateSessionRequest,
    CreateStudentRequest,
    SubmitAnswerRequest,
)


class PydanticSerializer(serializers.Serializer):
    """Validate a request body with the Pydantic model ``schema``.

    ``errors`` is a list of ``(loc, message)`` pairs (``loc`` starts with
    ``body``); ``validated_data`` is the Pydantic model instance.
    """

    schema: ClassVar[type[pydantic.BaseModel]]

    def __init__(self, data: Any = empty, **kwargs: Any) -> None:
        super().__init__(data=None if data is MISSING else data, **kwargs)

    def run_validation(self, data: Any = empty) -> pydantic.BaseModel:
        """Return the validated model or raise with FastAPI-style messages."""
        if data is empty or data is None:
            raise RequestValidationFailed([(("body",), "Field required")])
        try:
            # FastAPI validates bodies with from_attributes=True, which also
            # decides the wording of the "not an object" error.
            return self.schema.model_validate(data, from_attributes=True)
        except pydantic.ValidationError as error:
            raise RequestValidationFailed(pydantic_errors(error, "body")) from error

    def is_valid(self, *, raise_exception: bool = False) -> bool:
        """Validate once; keep the raw ``(loc, msg)`` pairs as ``errors``."""
        if not hasattr(self, "_validated_data"):
            try:
                self._validated_data = self.run_validation(self.initial_data)
                self._errors: list[tuple[Loc, str]] = []
            except RequestValidationFailed as error:
                self._validated_data = None
                self._errors = error.errors
        if self._errors and raise_exception:
            raise RequestValidationFailed(self._errors)
        return not self._errors

    @property
    def errors(self) -> list[tuple[Loc, str]]:  # type: ignore[override]
        """Return ``(loc, msg)`` pairs (empty when valid)."""
        return self._errors

    @property
    def validated_data(self) -> Any:
        """Return the Pydantic request model."""
        return self._validated_data

    def to_representation(self, instance: pydantic.BaseModel) -> dict[str, Any]:
        """Return the model as JSON-ready data."""
        return instance.model_dump(mode="json")


class CreateCohortSerializer(PydanticSerializer):
    """``POST /api/cohorts`` body: ``name`` (1-120 chars), optional ``region``."""

    schema = CreateCohortRequest


class CreateStudentSerializer(PydanticSerializer):
    """``POST /api/cohorts/{code}/students`` body: alias, age band, UI language."""

    schema = CreateStudentRequest


class CreateSessionSerializer(PydanticSerializer):
    """``POST /api/sessions`` body: ``student_id`` and optional ``ui_lang``."""

    schema = CreateSessionRequest


class SubmitAnswerSerializer(PydanticSerializer):
    """``POST /api/sessions/{id}/answers`` body: item and one kind of answer."""

    schema = SubmitAnswerRequest


def response_data(model: pydantic.BaseModel) -> dict[str, Any]:
    """Return a response model as JSON-ready data (FastAPI's ``response_model``)."""
    return model.model_dump(mode="json", by_alias=True)

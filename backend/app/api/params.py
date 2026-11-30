"""Query parameters per endpoint, with FastAPI's types, defaults and limits."""

from typing import Literal

from pydantic import BaseModel, Field


class ViewParams(BaseModel):
    """``?view=``: student (unknown/probing/assessed only) or tutor (full)."""

    view: Literal["student", "tutor"] = "student"


class SkillsParams(BaseModel):
    """``GET /api/skills``: ``band`` 1-5, ``active`` (default true)."""

    band: int | None = Field(default=None, ge=1, le=5)
    active: bool = True


class ResourcesParams(BaseModel):
    """``GET /api/skills/{id}/resources``: ``region`` and ``audience``."""

    region: str | None = None
    audience: Literal["learner", "tutor"] | None = None


class RegionParams(BaseModel):
    """``?region=``: two-letter country code (defaults to the cohort's)."""

    region: str | None = None


class BriefParams(BaseModel):
    """``GET /api/sessions/{id}/brief``: ``minutes`` 15-90 (default 30), ``region``."""

    minutes: int = Field(default=30, ge=15, le=90)
    region: str | None = None

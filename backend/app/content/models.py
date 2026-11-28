"""Typed models for the version-controlled content files in ``backend/data``.

Purpose:
    Parse ``skills.json``, ``items.json``, ``misconceptions.json`` and
    ``resources.json`` into immutable objects. Unknown keys are rejected so that
    typos in hand-edited content fail loudly instead of being ignored.

Input/output:
    Raw JSON dictionaries in, frozen Pydantic models out.

Errors:
    ``pydantic.ValidationError`` for malformed records. Cross-record rules
    (graph, references, languages) are checked in ``app.content.loader``.
"""

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

LanguageLoad = Literal["none", "low", "high"]
ReviewState = Literal["machine", "reviewed"]
ItemType = Literal["mc", "numeric"]

LANGUAGE_LOAD_RANK: dict[str, int] = {"none": 0, "low": 1, "high": 2}


class ContentModel(BaseModel):
    """Base class: immutable and strict about unknown keys."""

    model_config = ConfigDict(extra="forbid", frozen=True)


class SkillDef(ContentModel):
    """One node of the skill graph.

    ``year_intro`` follows the seed convention (year 1 is about age 6-7) and
    ``band`` groups two school years (1 = years 1-2 ... 5 = years 9-10).
    """

    id: str
    name_i18n: dict[str, str]
    strand: str
    nl_domain: str
    year_intro: int = Field(ge=1, le=13)
    prereqs: list[str]
    keystone: bool
    band: int = Field(ge=1, le=5)
    tier: Literal["mvp", "stretch"]
    active: bool
    i18n_review: dict[str, ReviewState] = Field(default_factory=dict)


class OptionDef(ContentModel):
    """An answer option. ``misconception`` names the error the option reveals."""

    id: str
    text_i18n: dict[str, str]
    misconception: str | None


class ItemDef(ContentModel):
    """A static or generated question.

    For ``type == "numeric"`` the options are not shown to the learner; they are
    the anticipated answers (one correct, the rest tagged with misconceptions)
    that a typed answer is matched against.

    ``seed`` is set only for generated items and reproduces them exactly.
    """

    id: str
    skill: str
    type: ItemType
    stem_i18n: dict[str, str]
    options: list[OptionDef]
    correct_option_id: str
    difficulty: int = Field(ge=1, le=5)
    anchor: bool
    band: int = Field(ge=1, le=5)
    language_load: LanguageLoad
    needs_translation: bool
    fluency: bool = False
    visual: dict[str, Any] | None = None
    pair: str | None = None
    i18n_review: dict[str, ReviewState] = Field(default_factory=dict)
    seed: int | None = None

    def option(self, option_id: str) -> OptionDef | None:
        """Return the option with ``option_id`` or ``None`` if it does not exist."""
        return next((opt for opt in self.options if opt.id == option_id), None)

    def signature(self) -> tuple[str, tuple[str, ...]]:
        """Return the English stem and sorted option texts.

        Two items with the same signature are the same question for the
        learner, whatever their IDs; used for coverage and "no repeats".
        """
        texts = sorted(option.text_i18n.get("en", "") for option in self.options)
        return self.stem_i18n.get("en", ""), tuple(texts)


class MisconceptionDef(ContentModel):
    """A named, diagnosable error pattern.

    ``description`` is the short technical label. ``learner_i18n`` and
    ``tutor_i18n`` are the explanations shown after a finished diagnostic: a
    friendly "common trap and how to avoid it" for the learner (with its own
    example, never a test question) and a "why and what to try" note for the
    tutor. ``i18n_review`` labels each language, English included, as
    ``machine`` (AI-drafted) until a person marks it ``reviewed``.
    """

    id: str
    description: str
    learner_i18n: dict[str, str] = Field(default_factory=dict)
    tutor_i18n: dict[str, str] = Field(default_factory=dict)
    i18n_review: dict[str, ReviewState] = Field(default_factory=dict)
    drafted_by: str | None = None


# Curation metadata that is never sent to clients.
INTERNAL_RESOURCE_FIELDS = {"verified", "todo", "notes", "last_checked", "checked_by"}


class ResourceDef(ContentModel):
    """A practice resource for a skill.

    Only entries with ``verified == True`` are ever shown, and only a person may
    set it after opening the page and checking content, level and licence.
    Unverified entries are curation candidates (``url`` set, ``notes`` saying
    what is still unchecked) or TODOs (``url`` is ``None``).

    ``regions`` lists ISO 3166-1 alpha-2 countries the resource is made for
    (``None`` = usable anywhere); ``curriculum`` optionally names the
    curriculum it follows (for example ``DE-BY-LehrplanPLUS``). ``audience``
    ``None`` counts as ``learner``.
    """

    skill_id: str
    title: str | None = None
    url: str | None = None
    provider: str | None = None
    language: str | None = None
    format: str | None = None
    audience: Literal["learner", "tutor"] | None = None
    regions: list[str] | None = None
    curriculum: str | None = None
    level: str | None = None
    license: str | None = None
    verified: bool = False
    last_checked: str | None = None
    checked_by: str | None = None
    notes: str | None = None
    todo: str | None = None

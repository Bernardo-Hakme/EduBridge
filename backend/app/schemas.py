"""Pydantic API contracts shared with frontend/src/api/types.ts.

Student-facing payloads (questions, answer responses, next steps) never carry
answer keys, correctness or misconception IDs. Tutor-facing results do, after
the session has finished.
"""

from datetime import datetime
from enum import StrEnum
from typing import Any, Literal

from pydantic import BaseModel, Field, field_validator

Translation = Literal["source", "machine", "reviewed"]


class ErrorBody(BaseModel):
    """Machine-readable code and human-readable message."""

    code: str
    message: str


class ErrorResponse(BaseModel):
    """The one error shape used by every endpoint."""

    error: ErrorBody


class HealthResponse(BaseModel):
    """Process health plus the versions that shape diagnostic results."""

    status: str
    content_version: str
    engine_version: str
    active_skills: int
    active_items: int
    generators: int
    languages: list[str]


class Skill(BaseModel):
    """Public skill-graph node, with no learner-specific state."""

    id: str
    name: str
    name_lang: str
    translation: Translation
    strand: str
    nl_domain: str
    year_intro: int
    band: int
    keystone: bool
    active: bool
    prerequisites: list[str]


class SkillsResponse(BaseModel):
    """Response containing the versioned skill graph."""

    content_version: str
    lang: str
    skills: list[Skill]


class Resource(BaseModel):
    """A verified practice resource."""

    skill_id: str
    title: str | None
    url: str | None
    provider: str | None
    language: str | None
    format: str | None
    audience: Literal["learner", "tutor"] | None
    regions: list[str] | None
    curriculum: str | None
    level: str | None
    license: str | None


class SkillResourcesResponse(BaseModel):
    """Verified resources for one skill (``lang`` first, English fallback)."""

    skill_id: str
    lang: str
    region: str | None
    resources: list[Resource]


class CreateCohortRequest(BaseModel):
    """Create a tutor's group of learners."""

    name: str = Field(min_length=1, max_length=120)
    region: str | None = Field(
        default=None,
        description="ISO 3166-1 alpha-2 country where the group is taught, e.g. DE",
    )


class CohortOut(BaseModel):
    """A cohort and the code learners join with."""

    id: str
    name: str
    join_code: str
    region: str | None
    created_at: datetime


class CreateStudentRequest(BaseModel):
    """A pseudonymous learner. Use a code or nickname, never a real name."""

    alias: str = Field(min_length=1, max_length=40)
    age_band: int = Field(ge=1, le=5)
    ui_lang: str = Field(min_length=2, max_length=8)

    @field_validator("alias")
    @classmethod
    def _strip_alias(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            raise ValueError("alias must not be blank")
        return stripped


class StudentOut(BaseModel):
    """A pseudonymous learner record."""

    id: str
    cohort_id: str
    alias: str
    age_band: int
    ui_lang: str
    created_at: datetime


class QuestionType(StrEnum):
    """Question formats that may be rendered by the frontend."""

    NUMERIC = "numeric"
    MULTIPLE_CHOICE = "multiple_choice"


class AnswerOption(BaseModel):
    """One option. The ID is what the client submits; never a position."""

    id: str
    text: str


class Question(BaseModel):
    """Client-safe question: no answer key, no misconception tags."""

    item_id: str
    skill_id: str
    seq: int
    type: QuestionType
    stem: str
    options: list[AnswerOption] | None = None
    lang: str
    translation: Translation
    language_load: Literal["none", "low", "high"]
    fluency: bool
    visual: dict[str, Any] | None = None


class GraphNodeState(StrEnum):
    """Graph colouring. Student view: unknown/probing/assessed only."""

    UNKNOWN = "unknown"
    PROBING = "probing"
    ASSESSED = "assessed"
    MASTERED = "mastered"
    INFERRED_MASTERED = "inferred_mastered"
    GAP = "gap"
    BLOCKED = "blocked"


class CreateSessionRequest(BaseModel):
    """Start a diagnostic for an existing student."""

    student_id: str
    ui_lang: str | None = None


class SessionStartedResponse(BaseModel):
    """New session and its first question."""

    session_id: str
    student_id: str
    status: Literal["next"]
    start_band: int
    max_questions: int
    first_question: Question
    graph_state: dict[str, GraphNodeState]


class SessionStatusResponse(BaseModel):
    """Where a session stands, for resuming it or reopening its result.

    Student-safe: no correctness and no misconceptions. ``question`` is the
    question on screen while the session is in progress.
    """

    session_id: str
    student_alias: str
    status: Literal["in_progress", "finished", "abandoned"]
    lang: str
    questions_asked: int
    max_questions: int
    started_at: datetime
    finished_at: datetime | None
    question: Question | None
    graph_state: dict[str, GraphNodeState]


class SubmitAnswerRequest(BaseModel):
    """Answer the current question with an option ID or a typed number."""

    item_id: str
    chosen_option_id: str | None = None
    numeric_answer: str | None = None
    response_ms: int | None = Field(default=None, ge=0, le=3_600_000)

    @field_validator("numeric_answer", mode="before")
    @classmethod
    def _numbers_as_text(cls, value: Any) -> Any:
        if isinstance(value, bool):
            raise ValueError("numeric_answer must be a number or text")
        return str(value) if isinstance(value, int | float) else value


class SubmitAnswerResponse(BaseModel):
    """What comes next. Deliberately no correctness and no misconceptions."""

    status: Literal["next", "done"]
    next_question: Question | None
    questions_asked: int
    graph_state: dict[str, GraphNodeState]


class SkillRef(BaseModel):
    """A skill ID with its display name."""

    skill_id: str
    name: str


class ObservedMisconception(BaseModel):
    """A misconception seen in this session (tutor view only).

    ``description`` is a one-sentence summary in the requested language when
    a translation exists (English otherwise). ``tutor_explanation`` says why
    learners make this error and what to try; ``translation`` is ``machine``
    for AI-drafted, unreviewed text.
    """

    id: str
    description: str
    count: int
    tutor_explanation: str | None = None
    explanation_lang: str | None = None
    translation: Translation | None = None


class AnswerReview(BaseModel):
    """One answered question with the key (tutor view, finished sessions only)."""

    seq: int
    item_id: str
    skill_id: str
    skill_name: str
    stem: str
    chosen_option_id: str | None
    chosen_text: str | None
    correct_text: str
    is_correct: bool
    misconception_id: str | None
    misconception_description: str | None


class PlanReason(BaseModel):
    """Why a skill is in the plan."""

    code: Literal["root_cause", "blocked_by", "unverified_prerequisites"]
    skill_ids: list[str]


class PlanStep(BaseModel):
    """One recovery step."""

    step: int
    skill_id: str
    name: str
    reason: PlanReason
    reason_text: str
    observed_misconceptions: list[ObservedMisconception]
    resources: list[Resource]
    suggested_practice: int


class SkillStateOut(BaseModel):
    """Final engine state for one skill."""

    skill_id: str
    name: str
    status: Literal["unknown", "mastered", "gap", "inferred_mastered", "blocked"]
    confidence: float
    source: Literal["tested", "inferred"]
    n_items: int
    n_correct: int


class LanguageFlag(BaseModel):
    """Non-verbal item right, verbal twin wrong: reading may be the barrier."""

    skill_id: str
    verbal_item_id: str
    nonverbal_item_id: str


class Explanation(BaseModel):
    """Plain-language summary for the tutor and where it came from."""

    text: str
    source: Literal["template", "llm"]


class StrandProgress(BaseModel):
    """Per strand: highest secure skill and the first gap (either may be null)."""

    strand: str
    secure: SkillRef | None
    first_gap: SkillRef | None


class TutorResultResponse(BaseModel):
    """Tutor-facing result of a finished session."""

    session_id: str
    student_alias: str
    is_simulated: bool
    content_version: str
    engine_version: str
    lang: str
    region: str | None
    questions_asked: int
    stopped_reason: Literal["complete", "max_questions", "wrong_streak"]
    root_causes: list[SkillRef]
    plan: list[PlanStep]
    blocked: list[SkillRef]
    unverified: list[SkillRef]
    floor_reached: bool
    floor_band: int | None
    secure_up_to: list[StrandProgress]
    misconceptions: list[ObservedMisconception]
    skill_states: list[SkillStateOut]
    answers: list[AnswerReview]
    language_flags: list[LanguageFlag]
    explanation: Explanation


class LearnerTip(BaseModel):
    """A friendly "common trap and how to avoid it" note, without any codes."""

    text: str
    lang: str
    translation: Translation


class NextStep(BaseModel):
    """A skill to practise, tips about the traps seen, and learner resources."""

    skill_id: str
    name: str
    tips: list[LearnerTip]
    resources: list[Resource]


class NextStepsResponse(BaseModel):
    """Student-facing summary: what to practise next. No scores."""

    session_id: str
    lang: str
    region: str | None
    message: str
    next_steps: list[NextStep]


class BriefBlock(BaseModel):
    """One timed part of the next tutoring session."""

    kind: Literal["warm_up", "explain", "practice", "check", "extend"]
    minutes: int
    title: str
    instructions: str
    skill_id: str | None = None
    skill_name: str | None = None
    misconceptions: list[str] = Field(default_factory=list)
    resources: list[Resource] = Field(default_factory=list)
    ai_drafted: bool = False


class CheckQuestion(BaseModel):
    """A fresh exit-check question with its answer (tutor view)."""

    skill_id: str
    item_id: str
    stem: str
    options: list[str]
    answer: str


class SessionBriefResponse(BaseModel):
    """Ready-to-use plan for the next tutoring session (tutor view).

    ``translation`` labels the brief's own wording (``machine`` for de/uk);
    blocks with ``ai_drafted`` use AI-drafted misconception explanations.
    """

    session_id: str
    student_alias: str
    is_simulated: bool
    lang: str
    translation: Translation
    region: str | None
    minutes: int
    focus: list[SkillRef]
    later: list[SkillRef]
    blocks: list[BriefBlock]
    check_questions: list[CheckQuestion]
    notes: list[str]
    coach_note: Explanation


class HeatmapStudent(BaseModel):
    """One learner row: latest finished session's state per skill."""

    id: str
    alias: str
    age_band: int
    session_id: str | None
    finished_at: datetime | None
    is_simulated: bool | None
    states: dict[str, str]
    root_causes: list[str]


class HeatmapResponse(BaseModel):
    """Student x skill status grid for a cohort."""

    cohort: CohortOut
    lang: str
    skills: list[Skill]
    students: list[HeatmapStudent]

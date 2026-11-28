"""Pydantic API contracts shared with frontend/src/api/types.ts."""

from enum import StrEnum

from pydantic import BaseModel, Field


class HealthResponse(BaseModel):
    """Minimal status payload for local health checks."""

    status: str


class Skill(BaseModel):
    """Public skill-graph node, with no learner-specific state."""

    id: str
    name: str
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
    skills: list[Skill]


class QuestionType(StrEnum):
    """Question formats that may be rendered by the frontend."""

    NUMERIC = "numeric"
    MULTIPLE_CHOICE = "multiple_choice"


class Question(BaseModel):
    """Client-safe question; the answer key is intentionally not represented."""

    id: str
    skill_id: str
    prompt: str
    type: QuestionType
    options: list[str] | None = None


class CreateSessionRequest(BaseModel):
    """Request to start a diagnostic for a named learner."""

    student_name: str = Field(min_length=1, max_length=120)


class CreateSessionResponse(BaseModel):
    """New session identifier and the first client-safe question."""

    session_id: str
    first_question: Question


class SubmitAnswerRequest(BaseModel):
    """A learner's submitted response for a question."""

    question_id: str
    answer: str | int | float


class SkillState(StrEnum):
    """Visual diagnostic state assigned to a graph skill."""

    MASTERED = "mastered"
    GAP = "gap"
    PROBING = "probing"
    UNKNOWN = "unknown"


class SubmitAnswerResponse(BaseModel):
    """Answer result and graph-state update for the diagnostic UI."""

    correct: bool
    finished: bool
    next_question: Question | None
    graph_state: dict[str, SkillState]


class ProfileItem(BaseModel):
    """Mastery percentage for a single skill."""

    skill_id: str
    name: str
    mastery_pct: int = Field(ge=0, le=100)


class PlanStep(BaseModel):
    """One recovery step with optional client-safe practice prompts."""

    step: int
    skill_id: str
    title: str
    practice_items: list[Question]


class SessionResultResponse(BaseModel):
    """Summary of a completed diagnostic and a proposed recovery plan."""

    profile: list[ProfileItem]
    root_causes: list[str]
    explanation: str
    plan: list[PlanStep]


class TeacherStudent(BaseModel):
    """One fictional or live learner row in the teacher class view."""

    id: str
    name: str
    mastery: dict[str, int]
    top_gap: str | None


class TeacherClassResponse(BaseModel):
    """Skill definitions and learner rows for the class heatmap."""

    skills: list[Skill]
    students: list[TeacherStudent]

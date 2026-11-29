"""SQLModel tables for cohorts, pseudonymous students and diagnostic sessions.

Privacy by design: a student is an alias, an age band and a UI language. There
are no fields for real names, contact details, nationality or origin. Deleting a
student cascades to their sessions, answers and skill states.

All timestamps are written in UTC. SQLite drops the offset on storage, so read
them back through :func:`as_utc`.
"""

from datetime import UTC, datetime
from uuid import uuid4

from sqlalchemy import CheckConstraint, UniqueConstraint
from sqlmodel import Field, SQLModel

SESSION_STATUSES = ("in_progress", "finished", "abandoned")
SKILL_STATUSES = ("unknown", "mastered", "gap", "inferred_mastered", "blocked")
SKILL_SOURCES = ("tested", "inferred")


def utc_now() -> datetime:
    """Return the current time as an aware UTC datetime."""
    return datetime.now(UTC)


def as_utc(value: datetime | None) -> datetime | None:
    """Attach UTC to a naive datetime read back from SQLite."""
    if value is None or value.tzinfo is not None:
        return value
    return value.replace(tzinfo=UTC)


def new_id() -> str:
    """Return a random UUID4 string primary key."""
    return str(uuid4())


def _in(column: str, values: tuple[str, ...]) -> str:
    """Build a SQL ``IN`` check for an enum-like text column."""
    quoted = ", ".join(f"'{value}'" for value in values)
    return f"{column} IN ({quoted})"


class Cohort(SQLModel, table=True):
    """A tutor's group of learners, joined with a short code.

    ``region`` is the ISO 3166-1 alpha-2 code of the country where the group is
    taught (for example ``DE``). It describes the place, never a learner's
    origin, and is used to prefer locally relevant resources.
    """

    id: str = Field(default_factory=new_id, primary_key=True)
    name: str = Field(max_length=120)
    join_code: str = Field(unique=True, index=True, max_length=16)
    region: str | None = Field(default=None, max_length=2)
    created_at: datetime = Field(default_factory=utc_now)


class Student(SQLModel, table=True):
    """A pseudonymous learner: alias, age band and preferred UI language only."""

    __table_args__ = (
        CheckConstraint("age_band BETWEEN 1 AND 5", name="ck_student_age_band"),
    )

    id: str = Field(default_factory=new_id, primary_key=True)
    cohort_id: str = Field(foreign_key="cohort.id", ondelete="CASCADE", index=True)
    alias: str = Field(max_length=40)
    age_band: int
    ui_lang: str = Field(max_length=8)
    created_at: datetime = Field(default_factory=utc_now)


class TestSession(SQLModel, table=True):
    """One diagnostic run for one student.

    ``current_item_id`` and ``option_order_json`` describe the question the
    learner is looking at; both are ``None`` once the session is finished.
    ``result_json`` holds the engine result for finished sessions.
    """

    __test__ = False  # not a pytest test class despite the name
    __table_args__ = (
        CheckConstraint(_in("status", SESSION_STATUSES), name="ck_session_status"),
    )

    id: str = Field(default_factory=new_id, primary_key=True)
    student_id: str = Field(foreign_key="student.id", ondelete="CASCADE", index=True)
    status: str = "in_progress"
    start_band: int
    ui_lang: str = Field(max_length=8)
    content_version: str
    engine_version: str
    current_item_id: str | None = None
    option_order_json: str | None = None
    question_count: int = 0
    started_at: datetime = Field(default_factory=utc_now)
    finished_at: datetime | None = None
    result_json: str | None = None


class Answer(SQLModel, table=True):
    """One submitted response. ``seq`` is 1-based within the session.

    ``item_seed`` reproduces generated items. ``numeric_answer`` keeps the
    normalized typed value for numeric items (``None`` for multiple choice).
    """

    __table_args__ = (UniqueConstraint("session_id", "seq", name="uq_answer_seq"),)

    id: int | None = Field(default=None, primary_key=True)
    session_id: str = Field(
        foreign_key="testsession.id", ondelete="CASCADE", index=True
    )
    seq: int
    item_id: str
    item_seed: int | None = None
    skill_id: str
    chosen_option_id: str | None = None
    numeric_answer: str | None = None
    is_correct: bool
    misconception_id: str | None = None
    response_ms: int | None = None
    answered_at: datetime = Field(default_factory=utc_now)


class SkillState(SQLModel, table=True):
    """Engine state for one skill in one session (materialized after each answer).

    Rows exist only for skills with evidence or an inferred state; a missing row
    means ``unknown``.
    """

    __table_args__ = (
        UniqueConstraint("session_id", "skill_id", name="uq_skillstate_skill"),
        CheckConstraint(_in("status", SKILL_STATUSES), name="ck_skillstate_status"),
        CheckConstraint(_in("source", SKILL_SOURCES), name="ck_skillstate_source"),
    )

    id: int | None = Field(default=None, primary_key=True)
    session_id: str = Field(
        foreign_key="testsession.id", ondelete="CASCADE", index=True
    )
    skill_id: str
    status: str
    confidence: float
    n_items: int = 0
    n_correct: int = 0
    source: str

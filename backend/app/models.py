"""SQLModel table declarations for future persisted learner and test data."""

from datetime import UTC, datetime

from sqlmodel import Field, SQLModel


class Student(SQLModel, table=True):
    """A learner record without authentication or account credentials."""

    id: int | None = Field(default=None, primary_key=True)
    name: str
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))


class TestSession(SQLModel, table=True):
    """A diagnostic session associated with one student."""

    id: str = Field(primary_key=True)
    student_id: int | None = Field(default=None, foreign_key="student.id")
    started_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    finished: bool = False


class AnswerRecord(SQLModel, table=True):
    """A submitted response; correctness remains server-side."""

    id: int | None = Field(default=None, primary_key=True)
    session_id: str = Field(foreign_key="testsession.id")
    question_id: str
    answer_text: str
    correct: bool


class SkillMastery(SQLModel, table=True):
    """A placeholder persisted mastery value for one learner and skill."""

    id: int | None = Field(default=None, primary_key=True)
    student_id: int = Field(foreign_key="student.id")
    skill_id: str
    mastery_pct: int = Field(ge=0, le=100)

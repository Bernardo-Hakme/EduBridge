"""Django models for cohorts, pseudonymous students and diagnostic sessions.

Privacy by design: a student is an alias, an age band and a UI language. There
are no fields for real names, contact details, nationality or origin. Deleting a
student cascades (in the database) to their sessions, answers and skill states.

The tables, columns, constraints and indexes are exactly the schema-version-3
tables the SQLModel backend created (``migrations/schema_v3.sql``), so existing
databases keep working unchanged. All timestamps are stored in UTC.
"""

from datetime import UTC, datetime
from uuid import uuid4

from django.db import models

SESSION_STATUSES = ("in_progress", "finished", "abandoned")
SKILL_STATUSES = ("unknown", "mastered", "gap", "inferred_mastered", "blocked")
SKILL_SOURCES = ("tested", "inferred")


def utc_now() -> datetime:
    """Return the current time as an aware UTC datetime."""
    return datetime.now(UTC)


def as_utc(value: datetime | None) -> datetime | None:
    """Attach UTC to a naive datetime (Django already returns aware values)."""
    if value is None or value.tzinfo is not None:
        return value
    return value.replace(tzinfo=UTC)


def new_id() -> str:
    """Return a random UUID4 string primary key."""
    return str(uuid4())


class Cohort(models.Model):
    """A tutor's group of learners, joined with a short code.

    ``region`` is the ISO 3166-1 alpha-2 code of the country where the group is
    taught (for example ``DE``). It describes the place, never a learner's
    origin, and is used to prefer locally relevant resources.
    """

    id = models.CharField(primary_key=True, default=new_id)
    name = models.CharField(max_length=120)
    join_code = models.CharField(max_length=16, unique=True)
    region = models.CharField(max_length=2, null=True, default=None)
    created_at = models.DateTimeField(default=utc_now)

    class Meta:
        db_table = "cohort"

    def __str__(self) -> str:
        return f"{self.name} ({self.join_code})"


class Student(models.Model):
    """A pseudonymous learner: alias, age band and preferred UI language only."""

    id = models.CharField(primary_key=True, default=new_id)
    cohort = models.ForeignKey(
        Cohort,
        on_delete=models.DB_CASCADE,
        db_column="cohort_id",
        db_index=True,
        db_constraint=True,
        related_name="students",
    )
    alias = models.CharField(max_length=40)
    age_band = models.IntegerField()
    ui_lang = models.CharField(max_length=8)
    created_at = models.DateTimeField(default=utc_now)

    class Meta:
        db_table = "student"
        constraints = [
            models.CheckConstraint(
                condition=models.Q(age_band__gte=1, age_band__lte=5),
                name="ck_student_age_band",
            )
        ]

    def __str__(self) -> str:
        return self.alias


class TestSession(models.Model):
    """One diagnostic run for one student.

    ``current_item_id`` and ``option_order_json`` describe the question the
    learner is looking at; both are ``None`` once the session is finished.
    ``result_json`` holds the engine result for finished sessions.
    """

    __test__ = False  # not a pytest test class despite the name

    id = models.CharField(primary_key=True, default=new_id)
    student = models.ForeignKey(
        Student,
        on_delete=models.DB_CASCADE,
        db_column="student_id",
        db_index=True,
        related_name="sessions",
    )
    status = models.CharField(default="in_progress")
    start_band = models.IntegerField()
    ui_lang = models.CharField(max_length=8)
    content_version = models.CharField()
    engine_version = models.CharField()
    current_item_id = models.CharField(null=True, default=None)
    option_order_json = models.CharField(null=True, default=None)
    question_count = models.IntegerField(default=0)
    started_at = models.DateTimeField(default=utc_now)
    finished_at = models.DateTimeField(null=True, default=None)
    result_json = models.CharField(null=True, default=None)

    class Meta:
        db_table = "testsession"
        constraints = [
            models.CheckConstraint(
                condition=models.Q(status__in=SESSION_STATUSES),
                name="ck_session_status",
            )
        ]

    def __str__(self) -> str:
        return f"{self.id} ({self.status})"


class Answer(models.Model):
    """One submitted response. ``seq`` is 1-based within the session.

    ``item_seed`` reproduces generated items. ``numeric_answer`` keeps the
    normalized typed value for numeric items (``None`` for multiple choice).
    """

    id = models.AutoField(primary_key=True)
    session = models.ForeignKey(
        TestSession,
        on_delete=models.DB_CASCADE,
        db_column="session_id",
        db_index=True,
        related_name="answers",
    )
    seq = models.IntegerField()
    item_id = models.CharField()
    item_seed = models.IntegerField(null=True, default=None)
    skill_id = models.CharField()
    chosen_option_id = models.CharField(null=True, default=None)
    numeric_answer = models.CharField(null=True, default=None)
    is_correct = models.BooleanField()
    misconception_id = models.CharField(null=True, default=None)
    response_ms = models.IntegerField(null=True, default=None)
    answered_at = models.DateTimeField(default=utc_now)

    class Meta:
        db_table = "answer"
        constraints = [
            models.UniqueConstraint(fields=["session", "seq"], name="uq_answer_seq")
        ]

    def __str__(self) -> str:
        return f"{self.session_id}#{self.seq}"


class SkillState(models.Model):
    """Engine state for one skill in one session (materialized after each answer).

    Rows exist only for skills with evidence or an inferred state; a missing row
    means ``unknown``.
    """

    id = models.AutoField(primary_key=True)
    session = models.ForeignKey(
        TestSession,
        on_delete=models.DB_CASCADE,
        db_column="session_id",
        db_index=True,
        related_name="skill_states",
    )
    skill_id = models.CharField()
    status = models.CharField()
    confidence = models.FloatField()
    n_items = models.IntegerField(default=0)
    n_correct = models.IntegerField(default=0)
    source = models.CharField()

    class Meta:
        db_table = "skillstate"
        constraints = [
            models.UniqueConstraint(
                fields=["session", "skill_id"], name="uq_skillstate_skill"
            ),
            models.CheckConstraint(
                condition=models.Q(status__in=SKILL_STATUSES),
                name="ck_skillstate_status",
            ),
            models.CheckConstraint(
                condition=models.Q(source__in=SKILL_SOURCES),
                name="ck_skillstate_source",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.session_id}:{self.skill_id}={self.status}"

"""Database schema: pragmas, constraints, cascades, seed idempotency, versions."""

import sqlite3
from collections.abc import Iterator

import pytest
from django.db import IntegrityError, connection, transaction

from app.db import (
    SCHEMA_VERSION,
    SchemaMismatchError,
    check_schema_version,
    schema_statements,
)
from app.models import Answer, Cohort, SkillState, Student, TestSession, new_id
from app.seed import DEMO_JOIN_CODE, DEMO_STUDENTS, seed_demo_data
from tests.conftest import make_client


@pytest.fixture()
def db() -> Iterator[None]:
    """Run the test in a transaction that is rolled back afterwards."""
    with transaction.atomic():
        yield
        transaction.set_rollback(True)


def _student(age_band: int = 3) -> Student:
    cohort = Cohort(name="Test cohort", join_code=new_id()[:8])
    cohort.save(force_insert=True)
    student = Student(cohort_id=cohort.id, alias="T-1", age_band=age_band, ui_lang="en")
    student.save(force_insert=True)
    return student


def _session_with_rows(student: Student) -> TestSession:
    session = TestSession(
        student_id=student.id,
        start_band=2,
        ui_lang="en",
        content_version="test",
        engine_version="test",
    )
    session.save(force_insert=True)
    Answer(
        session_id=session.id,
        seq=1,
        item_id="Q-N04",
        skill_id="N04",
        chosen_option_id="Q-N04-o1",
        is_correct=True,
    ).save(force_insert=True)
    SkillState(
        session_id=session.id,
        skill_id="N04",
        status="unknown",
        confidence=0.0,
        n_items=1,
        n_correct=1,
        source="tested",
    ).save(force_insert=True)
    return session


def _pragma(name: str):
    with connection.cursor() as cursor:
        cursor.execute(f"PRAGMA {name}")
        return cursor.fetchone()[0]


def test_sqlite_pragmas_are_enabled(db) -> None:
    assert _pragma("foreign_keys") == 1
    assert _pragma("journal_mode") == "wal"
    assert _pragma("user_version") == SCHEMA_VERSION


def test_schema_is_the_original_ddl() -> None:
    with connection.cursor() as cursor:
        cursor.execute(
            "SELECT sql FROM sqlite_master WHERE sql IS NOT NULL AND tbl_name IN "
            "('cohort', 'student', 'testsession', 'answer', 'skillstate') "
            "ORDER BY rowid"
        )
        actual = [" ".join(row[0].split()) for row in cursor.fetchall()]
    assert actual == [" ".join(sql.split()) for sql in schema_statements()]


def test_primary_keys_are_uuid_strings(db) -> None:
    student = _student()
    assert len(student.id) == 36 and student.id.count("-") == 4
    assert len(student.cohort_id) == 36


def test_deleting_student_cascades(db) -> None:
    student = _student()
    session_id = _session_with_rows(student).id
    student.delete()
    assert not TestSession.objects.filter(pk=session_id).exists()
    assert Answer.objects.filter(session_id=session_id).count() == 0
    assert SkillState.objects.filter(session_id=session_id).count() == 0


def test_cascade_is_done_by_the_database(db) -> None:
    """Deleting with raw SQL (no ORM collector) still removes dependent rows."""
    student = _student()
    session_id = _session_with_rows(student).id
    with connection.cursor() as cursor:
        cursor.execute("DELETE FROM student WHERE id = %s", [student.id])
    assert not TestSession.objects.filter(pk=session_id).exists()
    assert Answer.objects.filter(session_id=session_id).count() == 0


def test_answer_seq_is_unique_per_session(db) -> None:
    session = _session_with_rows(_student())
    with pytest.raises(IntegrityError), transaction.atomic():
        Answer(
            session_id=session.id, seq=1, item_id="x", skill_id="N04", is_correct=False
        ).save(force_insert=True)


def test_skill_state_is_unique_per_session_and_skill(db) -> None:
    session = _session_with_rows(_student())
    with pytest.raises(IntegrityError), transaction.atomic():
        SkillState(
            session_id=session.id,
            skill_id="N04",
            status="gap",
            confidence=0.6,
            source="tested",
        ).save(force_insert=True)


def test_join_code_is_unique(db) -> None:
    Cohort(name="A", join_code="DUPL1").save(force_insert=True)
    with pytest.raises(IntegrityError), transaction.atomic():
        Cohort(name="B", join_code="DUPL1").save(force_insert=True)


@pytest.mark.parametrize("age_band", [0, 6])
def test_age_band_is_checked(db, age_band: int) -> None:
    with pytest.raises(IntegrityError), transaction.atomic():
        _student(age_band=age_band)


def test_status_values_are_checked(db) -> None:
    session = _session_with_rows(_student())
    session.status = "paused"
    with pytest.raises(IntegrityError), transaction.atomic():
        session.save()


def test_foreign_keys_are_enforced(db) -> None:
    with pytest.raises(IntegrityError), transaction.atomic():
        Student(cohort_id="missing", alias="X", age_band=1, ui_lang="en").save(
            force_insert=True
        )


def test_seed_is_idempotent(db) -> None:
    seed_demo_data()
    seed_demo_data()
    cohorts = list(Cohort.objects.filter(join_code=DEMO_JOIN_CODE))
    assert len(cohorts) == 1
    aliases = Student.objects.filter(cohort_id=cohorts[0].id).values_list(
        "alias", flat=True
    )
    assert sorted(aliases) == sorted(alias for alias, _, _ in DEMO_STUDENTS)


def test_delete_student_endpoint_cascades() -> None:
    student = _student()
    session_id = _session_with_rows(student).id
    with make_client() as client:
        assert client.delete(f"/api/students/{student.id}").status_code == 204
        assert client.delete(f"/api/students/{student.id}").status_code == 404
    assert not Student.objects.filter(pk=student.id).exists()
    assert not TestSession.objects.filter(pk=session_id).exists()
    assert Answer.objects.filter(session_id=session_id).count() == 0


def test_schema_version_mismatch_fails_loudly(tmp_path) -> None:
    old = sqlite3.connect(tmp_path / "old.db")
    for statement in schema_statements():  # tables without our user_version stamp
        old.execute(statement)
    with pytest.raises(SchemaMismatchError, match="python -m app.seed --reset"):
        check_schema_version(old.cursor())
    old.close()


def test_new_and_current_databases_pass_the_version_check(tmp_path) -> None:
    fresh = sqlite3.connect(tmp_path / "fresh.db")
    assert check_schema_version(fresh.cursor()) == 0
    for statement in schema_statements():
        fresh.execute(statement)
    fresh.execute(f"PRAGMA user_version = {SCHEMA_VERSION}")
    assert check_schema_version(fresh.cursor()) == SCHEMA_VERSION
    fresh.close()

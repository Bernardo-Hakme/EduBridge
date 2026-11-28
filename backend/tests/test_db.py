"""Database schema: pragmas, constraints, cascades, seed idempotency."""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.exc import IntegrityError
from sqlmodel import Session, SQLModel, create_engine, func, select

from app.db import SchemaMismatchError, create_db_and_tables, engine, make_engine
from app.main import app
from app.models import Answer, Cohort, SkillState, Student, TestSession, new_id
from app.seed import DEMO_JOIN_CODE, DEMO_STUDENTS, seed_demo_data


@pytest.fixture()
def db() -> Session:
    """Yield a session on the test database with tables created."""
    create_db_and_tables()
    with Session(engine) as session:
        yield session


def _student(db: Session, age_band: int = 3) -> Student:
    cohort = Cohort(name="Test cohort", join_code=new_id()[:8])
    db.add(cohort)
    db.flush()
    student = Student(cohort_id=cohort.id, alias="T-1", age_band=age_band, ui_lang="en")
    db.add(student)
    db.flush()
    return student


def _session_with_rows(db: Session, student: Student) -> TestSession:
    session = TestSession(
        student_id=student.id,
        start_band=2,
        ui_lang="en",
        content_version="test",
        engine_version="test",
    )
    db.add(session)
    db.flush()
    db.add(
        Answer(
            session_id=session.id,
            seq=1,
            item_id="Q-N04",
            skill_id="N04",
            chosen_option_id="Q-N04-o1",
            is_correct=True,
        )
    )
    db.add(
        SkillState(
            session_id=session.id,
            skill_id="N04",
            status="unknown",
            confidence=0.0,
            n_items=1,
            n_correct=1,
            source="tested",
        )
    )
    db.flush()
    return session


def _count(db: Session, model, **filters) -> int:
    statement = select(func.count()).select_from(model)
    for name, value in filters.items():
        statement = statement.where(getattr(model, name) == value)
    return db.exec(statement).one()


def test_sqlite_pragmas_are_enabled(db: Session) -> None:
    connection = db.connection()
    assert connection.exec_driver_sql("PRAGMA foreign_keys").scalar() == 1
    assert connection.exec_driver_sql("PRAGMA journal_mode").scalar() == "wal"


def test_primary_keys_are_uuid_strings(db: Session) -> None:
    student = _student(db)
    assert len(student.id) == 36 and student.id.count("-") == 4
    assert len(student.cohort_id) == 36


def test_deleting_student_cascades(db: Session) -> None:
    student = _student(db)
    session_id = _session_with_rows(db, student).id
    db.commit()
    db.delete(student)
    db.commit()
    db.expire_all()
    assert db.get(TestSession, session_id) is None
    assert _count(db, Answer, session_id=session_id) == 0
    assert _count(db, SkillState, session_id=session_id) == 0


def test_answer_seq_is_unique_per_session(db: Session) -> None:
    session = _session_with_rows(db, _student(db))
    db.add(
        Answer(
            session_id=session.id, seq=1, item_id="x", skill_id="N04", is_correct=False
        )
    )
    with pytest.raises(IntegrityError):
        db.flush()


def test_skill_state_is_unique_per_session_and_skill(db: Session) -> None:
    session = _session_with_rows(db, _student(db))
    db.add(
        SkillState(
            session_id=session.id,
            skill_id="N04",
            status="gap",
            confidence=0.6,
            source="tested",
        )
    )
    with pytest.raises(IntegrityError):
        db.flush()


def test_join_code_is_unique(db: Session) -> None:
    db.add(Cohort(name="A", join_code="DUPL1"))
    db.add(Cohort(name="B", join_code="DUPL1"))
    with pytest.raises(IntegrityError):
        db.flush()


@pytest.mark.parametrize("age_band", [0, 6])
def test_age_band_is_checked(db: Session, age_band: int) -> None:
    with pytest.raises(IntegrityError):
        _student(db, age_band=age_band)


def test_status_values_are_checked(db: Session) -> None:
    session = _session_with_rows(db, _student(db))
    session.status = "paused"
    db.add(session)
    with pytest.raises(IntegrityError):
        db.flush()


def test_foreign_keys_are_enforced(db: Session) -> None:
    db.add(Student(cohort_id="missing", alias="X", age_band=1, ui_lang="en"))
    with pytest.raises(IntegrityError):
        db.flush()


def test_seed_is_idempotent(db: Session) -> None:
    seed_demo_data(db)
    seed_demo_data(db)
    cohorts = db.exec(select(Cohort).where(Cohort.join_code == DEMO_JOIN_CODE)).all()
    assert len(cohorts) == 1
    aliases = db.exec(select(Student.alias).where(Student.cohort_id == cohorts[0].id))
    assert sorted(aliases.all()) == sorted(alias for alias, _, _ in DEMO_STUDENTS)


def test_delete_student_endpoint_cascades() -> None:
    with TestClient(app) as client, Session(engine) as db:
        student = _student(db)
        session = _session_with_rows(db, student)
        db.commit()
        student_id, session_id = student.id, session.id

        assert client.delete(f"/api/students/{student_id}").status_code == 204
        assert client.delete(f"/api/students/{student_id}").status_code == 404

        db.expire_all()
        assert db.get(Student, student_id) is None
        assert db.get(TestSession, session_id) is None
        assert _count(db, Answer, session_id=session_id) == 0


def test_schema_version_mismatch_fails_loudly(tmp_path) -> None:
    url = f"sqlite:///{tmp_path / 'old.db'}"
    old = create_engine(url)
    SQLModel.metadata.create_all(old)  # tables without our user_version stamp
    old.dispose()
    with pytest.raises(SchemaMismatchError, match="python -m app.seed --reset"):
        create_db_and_tables(make_engine(url))

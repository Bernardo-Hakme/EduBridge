"""Cohort, student-enrolment and heatmap endpoints."""

import secrets

from fastapi import APIRouter, Depends
from sqlalchemy.exc import IntegrityError
from sqlmodel import Session, select

from app.content.loader import get_content
from app.db import get_session
from app.errors import ApiError
from app.i18n import RequestLanguage, check_language, check_region
from app.models import Cohort, Student, TestSession, as_utc
from app.presenters import heatmap_states, skill_out
from app.schemas import (
    CohortOut,
    CreateCohortRequest,
    CreateStudentRequest,
    HeatmapResponse,
    HeatmapStudent,
    StudentOut,
)

router = APIRouter(tags=["cohorts"])
JOIN_CODE_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"  # no 0/O, 1/I
JOIN_CODE_LENGTH = 6


def cohort_out(cohort: Cohort) -> CohortOut:
    """Return the API view of a cohort."""
    return CohortOut(
        id=cohort.id,
        name=cohort.name,
        join_code=cohort.join_code,
        region=cohort.region,
        created_at=as_utc(cohort.created_at),
    )


def student_out(student: Student) -> StudentOut:
    """Return the API view of a student."""
    return StudentOut(
        id=student.id,
        cohort_id=student.cohort_id,
        alias=student.alias,
        age_band=student.age_band,
        ui_lang=student.ui_lang,
        created_at=as_utc(student.created_at),
    )


def cohort_by_code(db: Session, code: str) -> Cohort:
    """Return the cohort with join code ``code`` (case-insensitive).

    Raises:
        ApiError: 404 ``cohort_not_found``.
    """
    cohort = db.exec(select(Cohort).where(Cohort.join_code == code.upper())).first()
    if cohort is None:
        raise ApiError(404, "cohort_not_found", f"No cohort with code {code!r}")
    return cohort


@router.post("/cohorts", response_model=CohortOut, status_code=201)
def create_cohort(
    payload: CreateCohortRequest, db: Session = Depends(get_session)
) -> CohortOut:
    """Create a cohort with a random six-character join code.

    ``region`` (optional) is the country where the group is taught.
    """
    region = check_region(payload.region)
    for _ in range(10):
        code = "".join(
            secrets.choice(JOIN_CODE_ALPHABET) for _ in range(JOIN_CODE_LENGTH)
        )
        cohort = Cohort(name=payload.name.strip(), join_code=code, region=region)
        db.add(cohort)
        try:
            db.commit()
        except IntegrityError:
            db.rollback()
            continue
        db.refresh(cohort)
        return cohort_out(cohort)
    raise ApiError(503, "join_code_exhausted", "Could not allocate a join code")


@router.post("/cohorts/{code}/students", response_model=StudentOut, status_code=201)
def create_student(
    code: str, payload: CreateStudentRequest, db: Session = Depends(get_session)
) -> StudentOut:
    """Enrol a pseudonymous student (alias, age band, UI language)."""
    cohort = cohort_by_code(db, code)
    student = Student(
        cohort_id=cohort.id,
        alias=payload.alias,
        age_band=payload.age_band,
        ui_lang=check_language(payload.ui_lang),
    )
    db.add(student)
    db.commit()
    db.refresh(student)
    return student_out(student)


@router.get("/cohorts/{code}/heatmap", response_model=HeatmapResponse)
def get_heatmap(
    code: str,
    language: RequestLanguage = Depends(),
    db: Session = Depends(get_session),
) -> HeatmapResponse:
    """Return student x skill status from each student's latest finished session.

    Students without a finished session have an empty ``states`` map. Rows from
    simulated sessions carry ``is_simulated: true``.
    """
    content = get_content()
    lang = language.or_default()
    cohort = cohort_by_code(db, code)
    students = db.exec(
        select(Student).where(Student.cohort_id == cohort.id).order_by(Student.alias)
    ).all()
    rows = []
    for student in students:
        latest = db.exec(
            select(TestSession)
            .where(
                TestSession.student_id == student.id,
                TestSession.status == "finished",
            )
            .order_by(TestSession.finished_at.desc())
        ).first()
        states, root_causes, is_simulated = heatmap_states(
            latest.result_json if latest else None
        )
        rows.append(
            HeatmapStudent(
                id=student.id,
                alias=student.alias,
                age_band=student.age_band,
                session_id=latest.id if latest else None,
                finished_at=as_utc(latest.finished_at) if latest else None,
                is_simulated=is_simulated,
                states=states,
                root_causes=root_causes,
            )
        )
    return HeatmapResponse(
        cohort=cohort_out(cohort),
        lang=lang,
        skills=[skill_out(skill, lang) for skill in content.active_skills()],
        students=rows,
    )

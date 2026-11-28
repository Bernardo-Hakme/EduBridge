"""Diagnostic session endpoints: start, answer, results."""

from typing import Literal

from fastapi import APIRouter, Depends, Query
from sqlmodel import Session

from app.config import settings
from app.content.loader import get_content
from app.db import get_session
from app.diagnostic import current_item, start_session, submit_answer
from app.errors import ApiError
from app.i18n import RequestLanguage, check_language, check_region
from app.models import Cohort, Student, TestSession
from app.presenters import graph_state, next_steps, question_out, tutor_result
from app.schemas import (
    CreateSessionRequest,
    NextStepsResponse,
    SessionStartedResponse,
    SubmitAnswerRequest,
    SubmitAnswerResponse,
    TutorResultResponse,
)

router = APIRouter(tags=["sessions"])
ViewParam = Literal["student", "tutor"]
VIEW_QUERY = Query(
    default="student",
    description="student: graph shows only unknown/probing/assessed; "
    "tutor: full engine states",
)


def _session_and_student(db: Session, session_id: str) -> tuple[TestSession, Student]:
    """Load a session and its student.

    Raises:
        ApiError: 404 ``session_not_found``.
    """
    session = db.get(TestSession, session_id)
    if session is None:
        raise ApiError(404, "session_not_found", "Session not found")
    return session, db.get(Student, session.student_id)


REGION_QUERY = Query(
    default=None,
    description="Two-letter country code; defaults to the student's cohort region",
)


def _region(db: Session, student: Student, override: str | None) -> str | None:
    """Return ``?region=`` if given, else the cohort's region."""
    if override:
        return check_region(override)
    cohort = db.get(Cohort, student.cohort_id)
    return cohort.region if cohort else None


def _finished(session: TestSession) -> None:
    """Raise 409 ``session_not_finished`` unless the session has a result."""
    if session.status != "finished" or not session.result_json:
        raise ApiError(409, "session_not_finished", "The session has no result yet")


@router.post("/sessions", response_model=SessionStartedResponse, status_code=201)
def create_session(
    payload: CreateSessionRequest,
    view: ViewParam = VIEW_QUERY,
    language: RequestLanguage = Depends(),
    db: Session = Depends(get_session),
) -> SessionStartedResponse:
    """Start a session for an existing student and return the first question.

    The language is the body's ``ui_lang``, else ``?lang=``/``Accept-Language``,
    else the student's ``ui_lang``.
    """
    content = get_content()
    student = db.get(Student, payload.student_id)
    if student is None:
        raise ApiError(404, "student_not_found", "Student not found")
    ui_lang = (
        check_language(payload.ui_lang)
        if payload.ui_lang
        else language.or_default(student.ui_lang)
    )
    outcome = start_session(
        db,
        content,
        student,
        ui_lang=ui_lang,
        max_questions=settings.engine_max_questions,
    )
    return SessionStartedResponse(
        session_id=outcome.session.id,
        student_id=student.id,
        status="next",
        start_band=outcome.session.start_band,
        max_questions=settings.engine_max_questions,
        first_question=question_out(outcome.next_item, outcome.session, seq=1),
        graph_state=graph_state(outcome.run, outcome.next_item, view),
    )


@router.post("/sessions/{session_id}/answers", response_model=SubmitAnswerResponse)
def post_answer(
    session_id: str,
    payload: SubmitAnswerRequest,
    view: ViewParam = VIEW_QUERY,
    db: Session = Depends(get_session),
) -> SubmitAnswerResponse:
    """Submit the answer to the current question and get the next one.

    ``item_id`` must be the question the session is showing (409
    ``item_mismatch``). Re-sending an already answered item changes nothing and
    returns the current state. The response never says whether the answer was
    right.
    """
    content = get_content()
    session, student = _session_and_student(db, session_id)
    outcome = submit_answer(
        db,
        content,
        session,
        student,
        item_id=payload.item_id,
        chosen_option_id=payload.chosen_option_id,
        numeric_answer=payload.numeric_answer,
        response_ms=payload.response_ms,
        max_questions=settings.engine_max_questions,
    )
    session = outcome.session
    item = current_item(content, session)
    asked = outcome.run.questions_asked
    return SubmitAnswerResponse(
        status="next" if item is not None else "done",
        next_question=question_out(item, session, seq=asked + 1) if item else None,
        questions_asked=asked,
        graph_state=graph_state(outcome.run, item, view),
    )


@router.get("/sessions/{session_id}/result", response_model=TutorResultResponse)
def get_session_result(
    session_id: str,
    region: str | None = REGION_QUERY,
    language: RequestLanguage = Depends(),
    db: Session = Depends(get_session),
) -> TutorResultResponse:
    """Return the tutor-facing result: root causes, plan, misconceptions.

    Language: ``?lang=``/``Accept-Language``, else the session's language.
    Learner resources in the plan use the session's language.
    """
    session, student = _session_and_student(db, session_id)
    _finished(session)
    return tutor_result(
        get_content(),
        session,
        student,
        language.or_default(session.ui_lang),
        _region(db, student, region),
    )


@router.get("/sessions/{session_id}/next-steps", response_model=NextStepsResponse)
def get_next_steps(
    session_id: str,
    region: str | None = REGION_QUERY,
    language: RequestLanguage = Depends(),
    db: Session = Depends(get_session),
) -> NextStepsResponse:
    """Return the student-facing "next steps" view (no scores, no misconceptions)."""
    session, student = _session_and_student(db, session_id)
    _finished(session)
    return next_steps(
        get_content(),
        session,
        language.or_default(session.ui_lang),
        _region(db, student, region),
    )

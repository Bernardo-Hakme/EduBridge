"""Diagnostic session endpoints: start, resume, answer, results.

Without accounts, a browser remembers its latest session in an ``HttpOnly``
cookie that holds only the session ID (random UUID). ``GET
/sessions/current`` resumes it; ``DELETE /sessions/current`` forgets it on
this device ("next learner"). The session data itself stays in the database,
where the tutor views need it anyway.
"""

from datetime import timedelta

from rest_framework.response import Response

from app.api.cookies import (
    SESSION_COOKIE,
    cleared_session_cookie,
    session_cookie,
    set_cookie_header,
)
from app.api.params import BriefParams, RegionParams, ViewParams
from app.api.request import raise_if_invalid, read_body, validate_query
from app.api.serializers import (
    CreateSessionSerializer,
    SubmitAnswerSerializer,
    response_data,
)
from app.api.views.base import ApiView
from app.brief import build_brief
from app.config import settings
from app.content.loader import get_content
from app.diagnostic import (
    current_item,
    load_answers,
    load_run,
    start_session,
    submit_answer,
)
from app.errors import ApiError
from app.i18n import RequestLanguage, check_language, check_region
from app.models import Cohort, Student, TestSession, as_utc, utc_now
from app.presenters import graph_state, next_steps, question_out, tutor_result
from app.schemas import (
    SessionStartedResponse,
    SessionStatusResponse,
    SubmitAnswerResponse,
)


def _session_and_student(session_id: str) -> tuple[TestSession, Student]:
    """Load a session and its student.

    Raises:
        ApiError: 404 ``session_not_found``.
    """
    session = TestSession.objects.filter(pk=session_id).first()
    if session is None:
        raise ApiError(404, "session_not_found", "Session not found")
    return session, Student.objects.filter(pk=session.student_id).first()


def _region(student: Student, override: str | None) -> str | None:
    """Return ``?region=`` if given, else the cohort's region."""
    if override:
        return check_region(override)
    cohort = Cohort.objects.filter(pk=student.cohort_id).first()
    return cohort.region if cohort else None


def _session_status(
    session: TestSession, student: Student, view: str
) -> SessionStatusResponse:
    """Return the resumable state of ``session`` (student-safe)."""
    content = get_content()
    run = load_run(content, session, student, settings.engine_max_questions)
    item = current_item(content, session)
    asked = run.questions_asked
    return SessionStatusResponse(
        session_id=session.id,
        student_alias=student.alias,
        status=session.status,
        lang=session.ui_lang,
        questions_asked=asked,
        max_questions=settings.engine_max_questions,
        started_at=as_utc(session.started_at),
        finished_at=as_utc(session.finished_at),
        question=question_out(item, session, seq=asked + 1) if item else None,
        graph_state=graph_state(run, item, view),
    )


def _finished(session: TestSession) -> None:
    """Raise 409 ``session_not_finished`` unless the session has a result."""
    if session.status != "finished" or not session.result_json:
        raise ApiError(409, "session_not_finished", "The session has no result yet")


class SessionCreateView(ApiView):
    """``POST /api/sessions?view=`` → 201 and the ``edubridge_session`` cookie."""

    http_method_names = ["post"]

    def post(self, request, *args, **kwargs) -> Response:
        """Start a session for an existing student and return the first question.

        The language is the body's ``ui_lang``, else ``?lang=``/
        ``Accept-Language``, else the student's ``ui_lang``.

        Raises:
            ApiError: 404 ``student_not_found``; 400 ``unsupported_language``.
        """
        body = read_body(request)
        language = RequestLanguage.from_request(request)
        params, query_errors = validate_query(request, ViewParams)
        serializer = CreateSessionSerializer(data=body)
        serializer.is_valid()
        raise_if_invalid(query_errors, serializer.errors)
        payload = serializer.validated_data
        content = get_content()
        student = Student.objects.filter(pk=payload.student_id).first()
        if student is None:
            raise ApiError(404, "student_not_found", "Student not found")
        ui_lang = (
            check_language(payload.ui_lang)
            if payload.ui_lang
            else language.or_default(student.ui_lang)
        )
        outcome = start_session(
            content,
            student,
            ui_lang=ui_lang,
            max_questions=settings.engine_max_questions,
        )
        response = Response(
            response_data(
                SessionStartedResponse(
                    session_id=outcome.session.id,
                    student_id=student.id,
                    status="next",
                    start_band=outcome.session.start_band,
                    max_questions=settings.engine_max_questions,
                    first_question=question_out(
                        outcome.next_item, outcome.session, seq=1
                    ),
                    graph_state=graph_state(
                        outcome.run, outcome.next_item, params.view
                    ),
                )
            ),
            status=201,
        )
        response.cookies[SESSION_COOKIE] = session_cookie(outcome.session.id)
        return response


class CurrentSessionView(ApiView):
    """``GET /api/sessions/current`` and ``DELETE /api/sessions/current``."""

    http_method_names = ["get", "delete"]

    def get(self, request, *args, **kwargs) -> Response:
        """Return this browser's latest session: resume it or reopen its result.

        Raises:
            ApiError: 404 ``no_current_session`` if no cookie is set, the
                session no longer exists (for example the student was
                deleted), or it is older than ``SESSION_COOKIE_HOURS``; the
                cookie is then cleared.
        """
        params, errors = validate_query(request, ViewParams)
        raise_if_invalid(errors)
        session_id = request.COOKIES.get(SESSION_COOKIE)
        session = (
            TestSession.objects.filter(pk=session_id).first() if session_id else None
        )
        max_age = timedelta(hours=settings.session_cookie_hours)
        if session is None or utc_now() - as_utc(session.started_at) > max_age:
            raise ApiError(
                404,
                "no_current_session",
                "This browser has no recent diagnostic session",
                headers={"set-cookie": set_cookie_header(cleared_session_cookie())},
            )
        student = Student.objects.filter(pk=session.student_id).first()
        return Response(response_data(_session_status(session, student, params.view)))

    def delete(self, request, *args, **kwargs) -> Response:
        """Forget this browser's session ("next learner"). Stored data is kept."""
        response = Response(status=204)
        response.cookies[SESSION_COOKIE] = cleared_session_cookie()
        return response


class SessionDetailView(ApiView):
    """``GET /api/sessions/{session_id}?view=``."""

    http_method_names = ["get"]

    def get(self, request, session_id: str, *args, **kwargs) -> Response:
        """Return a session's state by ID (resume or reopen the result).

        Raises:
            ApiError: 404 ``session_not_found``.
        """
        params, errors = validate_query(request, ViewParams)
        raise_if_invalid(errors)
        session, student = _session_and_student(session_id)
        return Response(response_data(_session_status(session, student, params.view)))


class SessionAnswerView(ApiView):
    """``POST /api/sessions/{session_id}/answers?view=``."""

    http_method_names = ["post"]

    def post(self, request, session_id: str, *args, **kwargs) -> Response:
        """Submit the answer to the current question and get the next one.

        ``item_id`` must be the question the session is showing (409
        ``item_mismatch``). Re-sending an already answered item changes nothing
        and returns the current state. The response never says whether the
        answer was right.
        """
        body = read_body(request)
        params, query_errors = validate_query(request, ViewParams)
        serializer = SubmitAnswerSerializer(data=body)
        serializer.is_valid()
        raise_if_invalid(query_errors, serializer.errors)
        payload = serializer.validated_data
        content = get_content()
        session, student = _session_and_student(session_id)
        outcome = submit_answer(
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
        return Response(
            response_data(
                SubmitAnswerResponse(
                    status="next" if item is not None else "done",
                    next_question=(
                        question_out(item, session, seq=asked + 1) if item else None
                    ),
                    questions_asked=asked,
                    graph_state=graph_state(outcome.run, item, params.view),
                )
            )
        )


class SessionResultView(ApiView):
    """``GET /api/sessions/{session_id}/result?region=&lang=`` (tutor view)."""

    http_method_names = ["get"]

    def get(self, request, session_id: str, *args, **kwargs) -> Response:
        """Return the tutor-facing result: root causes, plan, misconceptions.

        Language: ``?lang=``/``Accept-Language``, else the session's language.
        Learner resources in the plan use the session's language.
        """
        language = RequestLanguage.from_request(request)
        params, errors = validate_query(request, RegionParams)
        raise_if_invalid(errors)
        session, student = _session_and_student(session_id)
        _finished(session)
        return Response(
            response_data(
                tutor_result(
                    get_content(),
                    session,
                    student,
                    language.or_default(session.ui_lang),
                    _region(student, params.region),
                    answers=load_answers(session.id),
                )
            )
        )


class SessionNextStepsView(ApiView):
    """``GET /api/sessions/{session_id}/next-steps?region=&lang=`` (learner view)."""

    http_method_names = ["get"]

    def get(self, request, session_id: str, *args, **kwargs) -> Response:
        """Return the student-facing "next steps" (no scores, no misconceptions)."""
        language = RequestLanguage.from_request(request)
        params, errors = validate_query(request, RegionParams)
        raise_if_invalid(errors)
        session, student = _session_and_student(session_id)
        _finished(session)
        return Response(
            response_data(
                next_steps(
                    get_content(),
                    session,
                    language.or_default(session.ui_lang),
                    _region(student, params.region),
                )
            )
        )


class SessionBriefView(ApiView):
    """``GET /api/sessions/{session_id}/brief?minutes=&region=&lang=``."""

    http_method_names = ["get"]

    def get(self, request, session_id: str, *args, **kwargs) -> Response:
        """Return a timed plan for the next tutoring session (tutor view).

        Warm-up on a secure prerequisite, explain and practice blocks for the
        root causes first, and an exit check with fresh questions and answers.
        Only the coaching note may come from the optional LLM.
        """
        language = RequestLanguage.from_request(request)
        params, errors = validate_query(request, BriefParams)
        raise_if_invalid(errors)
        session, student = _session_and_student(session_id)
        _finished(session)
        return Response(
            response_data(
                build_brief(
                    get_content(),
                    session,
                    student,
                    load_answers(session.id),
                    language.or_default(session.ui_lang),
                    _region(student, params.region),
                    params.minutes,
                )
            )
        )

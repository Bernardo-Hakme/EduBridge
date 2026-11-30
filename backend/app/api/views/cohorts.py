"""Cohort, student-enrolment and heatmap endpoints."""

import secrets

from django.db import IntegrityError, transaction
from rest_framework.response import Response

from app.api.request import raise_if_invalid, read_body
from app.api.serializers import (
    CreateCohortSerializer,
    CreateStudentSerializer,
    response_data,
)
from app.api.views.base import ApiView
from app.content.loader import get_content
from app.errors import ApiError
from app.i18n import RequestLanguage, check_language, check_region
from app.models import Cohort, Student, TestSession, as_utc
from app.presenters import heatmap_states, skill_out
from app.schemas import CohortOut, HeatmapResponse, HeatmapStudent, StudentOut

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


def cohort_by_code(code: str) -> Cohort:
    """Return the cohort with join code ``code`` (case-insensitive).

    Raises:
        ApiError: 404 ``cohort_not_found``.
    """
    cohort = Cohort.objects.filter(join_code=code.upper()).first()
    if cohort is None:
        raise ApiError(404, "cohort_not_found", f"No cohort with code {code!r}")
    return cohort


class CohortCreateView(ApiView):
    """``POST /api/cohorts`` → 201."""

    http_method_names = ["post"]

    def post(self, request, *args, **kwargs) -> Response:
        """Create a cohort with a random six-character join code.

        ``region`` (optional) is the country where the group is taught.

        Raises:
            ApiError: 400 ``invalid_region``; 503 ``join_code_exhausted``.
        """
        serializer = CreateCohortSerializer(data=read_body(request))
        serializer.is_valid()
        raise_if_invalid(serializer.errors)
        payload = serializer.validated_data
        region = check_region(payload.region)
        for _ in range(10):
            code = "".join(
                secrets.choice(JOIN_CODE_ALPHABET) for _ in range(JOIN_CODE_LENGTH)
            )
            cohort = Cohort(name=payload.name.strip(), join_code=code, region=region)
            try:
                with transaction.atomic():
                    cohort.save(force_insert=True)
            except IntegrityError:
                continue
            return Response(response_data(cohort_out(cohort)), status=201)
        raise ApiError(503, "join_code_exhausted", "Could not allocate a join code")


class CohortStudentsView(ApiView):
    """``POST /api/cohorts/{code}/students`` → 201."""

    http_method_names = ["post"]

    def post(self, request, code: str, *args, **kwargs) -> Response:
        """Enrol a pseudonymous student (alias, age band, UI language).

        Raises:
            ApiError: 404 ``cohort_not_found``; 400 ``unsupported_language``.
        """
        serializer = CreateStudentSerializer(data=read_body(request))
        serializer.is_valid()
        raise_if_invalid(serializer.errors)
        payload = serializer.validated_data
        cohort = cohort_by_code(code)
        student = Student(
            cohort_id=cohort.id,
            alias=payload.alias,
            age_band=payload.age_band,
            ui_lang=check_language(payload.ui_lang),
        )
        student.save(force_insert=True)
        return Response(response_data(student_out(student)), status=201)


class CohortHeatmapView(ApiView):
    """``GET /api/cohorts/{code}/heatmap?lang=``."""

    http_method_names = ["get"]

    def get(self, request, code: str, *args, **kwargs) -> Response:
        """Return student x skill status from each student's latest finished session.

        Students without a finished session have an empty ``states`` map. Rows
        from simulated sessions carry ``is_simulated: true``.
        """
        language = RequestLanguage.from_request(request)
        content = get_content()
        lang = language.or_default()
        cohort = cohort_by_code(code)
        rows = []
        for student in Student.objects.filter(cohort_id=cohort.id).order_by("alias"):
            finished = TestSession.objects.filter(
                student_id=student.id, status="finished"
            ).order_by("-finished_at")
            latest = next(iter(finished), None)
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
        return Response(
            response_data(
                HeatmapResponse(
                    cohort=cohort_out(cohort),
                    lang=lang,
                    skills=[
                        skill_out(skill, lang) for skill in content.active_skills()
                    ],
                    students=rows,
                )
            )
        )

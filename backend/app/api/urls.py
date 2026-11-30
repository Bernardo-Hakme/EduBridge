"""URL table for ``/api`` (the order matters: ``current`` before ``{id}``)."""

from django.urls import path

from app.api.views.cohorts import (
    CohortCreateView,
    CohortHeatmapView,
    CohortStudentsView,
)
from app.api.views.health import HealthView
from app.api.views.sessions import (
    CurrentSessionView,
    SessionAnswerView,
    SessionBriefView,
    SessionCreateView,
    SessionDetailView,
    SessionNextStepsView,
    SessionResultView,
)
from app.api.views.skills import SkillListView, SkillResourcesView
from app.api.views.students import StudentDetailView
from app.api.views.teacher import TeacherClassRedirectView

urlpatterns = [
    path("health", HealthView.as_view(), name="health"),
    path("skills", SkillListView.as_view(), name="skills"),
    path(
        "skills/<str:skill_id>/resources",
        SkillResourcesView.as_view(),
        name="skill-resources",
    ),
    path("cohorts", CohortCreateView.as_view(), name="cohorts"),
    path(
        "cohorts/<str:code>/students",
        CohortStudentsView.as_view(),
        name="cohort-students",
    ),
    path(
        "cohorts/<str:code>/heatmap", CohortHeatmapView.as_view(), name="cohort-heatmap"
    ),
    path("sessions", SessionCreateView.as_view(), name="sessions"),
    path("sessions/current", CurrentSessionView.as_view(), name="session-current"),
    path(
        "sessions/<str:session_id>", SessionDetailView.as_view(), name="session-detail"
    ),
    path(
        "sessions/<str:session_id>/answers",
        SessionAnswerView.as_view(),
        name="session-answers",
    ),
    path(
        "sessions/<str:session_id>/result",
        SessionResultView.as_view(),
        name="session-result",
    ),
    path(
        "sessions/<str:session_id>/next-steps",
        SessionNextStepsView.as_view(),
        name="session-next-steps",
    ),
    path(
        "sessions/<str:session_id>/brief",
        SessionBriefView.as_view(),
        name="session-brief",
    ),
    path("students/<str:student_id>", StudentDetailView.as_view(), name="student"),
    path("teacher/class", TeacherClassRedirectView.as_view(), name="teacher-class"),
]

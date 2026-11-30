"""Deprecated alias for the old mock teacher dashboard route."""

from django.http import HttpResponse

from app.api.views.base import ApiView
from app.seed import DEMO_JOIN_CODE


class TeacherClassRedirectView(ApiView):
    """``GET /api/teacher/class`` (deprecated) → 307."""

    http_method_names = ["get"]

    def get(self, request, *args, **kwargs) -> HttpResponse:
        """Redirect to the demo cohort heatmap (``/api/cohorts/DEMO/heatmap``).

        Query strings are not carried over.
        """
        return redirect_response(f"/api/cohorts/{DEMO_JOIN_CODE}/heatmap")


def redirect_response(location: str) -> HttpResponse:
    """Return a bare 307 redirect (no body, no content type)."""
    response = HttpResponse(status=307)
    del response["Content-Type"]
    response["Location"] = location
    return response

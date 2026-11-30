"""Health-check endpoint."""

from rest_framework.response import Response

from app.api.serializers import response_data
from app.api.views.base import ApiView
from app.config import settings
from app.content.loader import get_content
from app.engine.adaptive import rules_for
from app.schemas import HealthResponse


class HealthView(ApiView):
    """``GET /api/health``: status, versions and counts of active content."""

    http_method_names = ["get"]

    def get(self, request, *args, **kwargs) -> Response:
        """Report that the API is up and which content and engine it serves."""
        content = get_content()
        return Response(
            response_data(
                HealthResponse(
                    status="ok",
                    content_version=content.version,
                    engine_version=rules_for(settings.engine_rules).version,
                    active_skills=len(content.active_skills()),
                    active_items=len(content.active_items()),
                    generators=len(content.generators),
                    languages=list(content.languages),
                )
            )
        )

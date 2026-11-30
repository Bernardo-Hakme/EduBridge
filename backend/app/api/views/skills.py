"""Skill graph and resource endpoints."""

from rest_framework.response import Response

from app.api.params import ResourcesParams, SkillsParams
from app.api.request import raise_if_invalid, validate_query
from app.api.serializers import response_data
from app.api.views.base import ApiView
from app.content.loader import get_content
from app.errors import ApiError
from app.i18n import RequestLanguage, check_region
from app.presenters import resources_out, skill_out
from app.schemas import SkillResourcesResponse, SkillsResponse


class SkillListView(ApiView):
    """``GET /api/skills?band=&active=&lang=``."""

    http_method_names = ["get"]

    def get(self, request, *args, **kwargs) -> Response:
        """Return the skill graph with names in the requested language.

        ``band`` (1-5) keeps only skills of that band; ``active=false`` also
        returns inactive skills. Language: ``?lang=`` or ``Accept-Language``,
        English fallback.
        """
        language = RequestLanguage.from_request(request)
        params, errors = validate_query(request, SkillsParams)
        raise_if_invalid(errors)
        content = get_content()
        lang = language.or_default()
        skills = [
            skill_out(skill, lang)
            for skill in content.skills
            if (skill.active or not params.active)
            and (params.band is None or skill.band == params.band)
        ]
        return Response(
            response_data(
                SkillsResponse(
                    content_version=content.version, lang=lang, skills=skills
                )
            )
        )


class SkillResourcesView(ApiView):
    """``GET /api/skills/{skill_id}/resources?region=&audience=&lang=``."""

    http_method_names = ["get"]

    def get(self, request, skill_id: str, *args, **kwargs) -> Response:
        """Return verified resources for a skill, best match first (may be empty).

        Ranking: ``lang`` (English only if nothing in ``lang``), then resources
        for ``region`` before universal ones; other countries' resources are
        dropped when ``region`` is given.

        Raises:
            ApiError: 404 ``skill_not_found``; 400 ``invalid_region``.
        """
        language = RequestLanguage.from_request(request)
        params, errors = validate_query(request, ResourcesParams)
        raise_if_invalid(errors)
        content = get_content()
        if skill_id not in content.skill_by_id:
            raise ApiError(404, "skill_not_found", f"Unknown skill {skill_id}")
        lang = language.or_default()
        code = check_region(params.region)
        return Response(
            response_data(
                SkillResourcesResponse(
                    skill_id=skill_id,
                    lang=lang,
                    region=code,
                    resources=resources_out(
                        content, skill_id, lang, code, params.audience
                    ),
                )
            )
        )

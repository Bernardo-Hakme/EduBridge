"""Skill graph and resource endpoints."""

from fastapi import APIRouter, Depends, Query

from app.content.loader import get_content
from app.errors import ApiError
from app.i18n import RequestLanguage
from app.presenters import resources_out, skill_out
from app.schemas import SkillResourcesResponse, SkillsResponse

router = APIRouter(tags=["skills"])


@router.get("/skills", response_model=SkillsResponse)
def get_skills(
    band: int | None = Query(default=None, ge=1, le=5),
    active: bool = Query(
        default=True, description="false also returns inactive skills"
    ),
    language: RequestLanguage = Depends(),
) -> SkillsResponse:
    """Return the skill graph with names in the requested language.

    Args:
        band: Only skills of this band.
        active: Only active skills (default) or all skills.
        language: ``?lang=`` or ``Accept-Language``; English fallback.

    Returns:
        SkillsResponse: Content version, language and skills in file order.
    """
    content = get_content()
    lang = language.or_default()
    skills = [
        skill_out(skill, lang)
        for skill in content.skills
        if (skill.active or not active) and (band is None or skill.band == band)
    ]
    return SkillsResponse(content_version=content.version, lang=lang, skills=skills)


@router.get("/skills/{skill_id}/resources", response_model=SkillResourcesResponse)
def get_skill_resources(
    skill_id: str, language: RequestLanguage = Depends()
) -> SkillResourcesResponse:
    """Return verified resources for a skill (English fallback, may be empty).

    Raises:
        ApiError: 404 ``skill_not_found``.
    """
    content = get_content()
    if skill_id not in content.skill_by_id:
        raise ApiError(404, "skill_not_found", f"Unknown skill {skill_id}")
    lang = language.or_default()
    return SkillResourcesResponse(
        skill_id=skill_id, lang=lang, resources=resources_out(content, skill_id, lang)
    )

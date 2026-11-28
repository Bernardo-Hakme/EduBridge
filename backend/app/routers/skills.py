"""Skill graph API endpoints."""

from fastapi import APIRouter

from app.content.loader import Content, get_content
from app.schemas import Skill, SkillsResponse

router = APIRouter(tags=["skills"])


def public_skills(content: Content) -> list[Skill]:
    """Return the active skills as client-safe graph nodes with English names.

    Args:
        content: Validated content.

    Returns:
        list[Skill]: Active skills in file order.
    """
    return [
        Skill(
            id=skill.id,
            name=skill.name_i18n["en"],
            strand=skill.strand,
            nl_domain=skill.nl_domain,
            year_intro=skill.year_intro,
            band=skill.band,
            keystone=skill.keystone,
            active=skill.active,
            prerequisites=skill.prereqs,
        )
        for skill in content.active_skills()
    ]


@router.get("/skills", response_model=SkillsResponse)
def get_skills() -> SkillsResponse:
    """Return the active skill graph from the version-controlled JSON source.

    Returns:
        SkillsResponse: Content version and active skills.
    """
    content = get_content()
    return SkillsResponse(
        content_version=content.version, skills=public_skills(content)
    )

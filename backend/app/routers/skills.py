"""Skill graph API endpoints."""

from fastapi import APIRouter

from app.content.loader import load_skills
from app.schemas import SkillsResponse

router = APIRouter(tags=["skills"])


@router.get("/skills", response_model=SkillsResponse)
def get_skills() -> SkillsResponse:
    """Return skill definitions from the version-controlled JSON source.

    Returns:
        SkillsResponse: All skills used to render the starter graph.
    """
    return SkillsResponse(skills=load_skills())

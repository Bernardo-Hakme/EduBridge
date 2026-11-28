"""Health-check endpoint."""

from fastapi import APIRouter

from app.content.loader import get_content
from app.engine import ENGINE_VERSION
from app.schemas import HealthResponse

router = APIRouter(tags=["health"])


@router.get("/health", response_model=HealthResponse)
def health_check() -> HealthResponse:
    """Report that the API is up and which content and engine it serves.

    Returns:
        HealthResponse: Status, versions and counts of active content.
    """
    content = get_content()
    return HealthResponse(
        status="ok",
        content_version=content.version,
        engine_version=ENGINE_VERSION,
        active_skills=len(content.active_skills()),
        active_items=len(content.active_items()),
        generators=len(content.generators),
        languages=list(content.languages),
    )

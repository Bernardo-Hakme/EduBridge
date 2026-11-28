"""Health-check endpoint."""

from fastapi import APIRouter

from app.schemas import HealthResponse

router = APIRouter(tags=["health"])


@router.get("/health", response_model=HealthResponse)
def health_check() -> HealthResponse:
    """Report that the API process is responsive.

    Returns:
        HealthResponse: The literal status ``ok``.
    """
    return HealthResponse(status="ok")

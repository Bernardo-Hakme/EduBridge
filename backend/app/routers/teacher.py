"""Deprecated alias for the old mock teacher dashboard route."""

from fastapi import APIRouter
from fastapi.responses import RedirectResponse

from app.seed import DEMO_JOIN_CODE

router = APIRouter(tags=["teacher"])


@router.get("/teacher/class", deprecated=True)
def get_teacher_class() -> RedirectResponse:
    """Redirect to the demo cohort heatmap (``/api/cohorts/DEMO/heatmap``).

    Returns:
        RedirectResponse: 307 redirect; query strings are not carried over.
    """
    return RedirectResponse(f"/api/cohorts/{DEMO_JOIN_CODE}/heatmap", status_code=307)

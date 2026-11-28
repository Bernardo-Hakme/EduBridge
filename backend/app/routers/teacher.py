"""Mock teacher class heatmap endpoint."""

from fastapi import APIRouter

from app.content.loader import get_content
from app.routers.skills import public_skills
from app.schemas import TeacherClassResponse, TeacherStudent

router = APIRouter(tags=["teacher"])


@router.get("/teacher/class", response_model=TeacherClassResponse)
def get_teacher_class() -> TeacherClassResponse:
    """Return seeded-looking fictional rows for the teacher dashboard mock.

    Returns:
        TeacherClassResponse: Skills and mastery percentages for demo students.
    """
    return TeacherClassResponse(
        skills=public_skills(get_content()),
        students=[
            TeacherStudent(
                id="demo-ada",
                name="MOCK: Ada",
                mastery={
                    "addition": 100,
                    "subtraction": 75,
                    "multiplication": 55,
                    "division": 30,
                },
                top_gap="division",
            ),
            TeacherStudent(
                id="demo-sam",
                name="MOCK: Sam",
                mastery={
                    "addition": 100,
                    "subtraction": 90,
                    "multiplication": 80,
                    "division": 65,
                },
                top_gap="division",
            ),
        ],
    )

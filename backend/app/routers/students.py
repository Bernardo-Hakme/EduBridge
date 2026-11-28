"""Student endpoints."""

from fastapi import APIRouter, Depends, Response
from sqlmodel import Session

from app.db import get_session
from app.errors import ApiError
from app.models import Student

router = APIRouter(tags=["students"])


@router.delete("/students/{student_id}", status_code=204)
def delete_student(student_id: str, db: Session = Depends(get_session)) -> Response:
    """Delete a student and, by cascade, their sessions, answers and states.

    Args:
        student_id: Student UUID.
        db: Database session.

    Returns:
        Response: Empty 204 response.

    Raises:
        ApiError: 404 ``student_not_found``.
    """
    student = db.get(Student, student_id)
    if student is None:
        raise ApiError(404, "student_not_found", "Student not found")
    db.delete(student)
    db.commit()
    return Response(status_code=204)

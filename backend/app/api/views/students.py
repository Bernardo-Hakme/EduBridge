"""Student endpoints."""

from rest_framework.response import Response

from app.api.views.base import ApiView
from app.errors import ApiError
from app.models import Student


class StudentDetailView(ApiView):
    """``DELETE /api/students/{student_id}`` → 204."""

    http_method_names = ["delete"]

    def delete(self, request, student_id: str, *args, **kwargs) -> Response:
        """Delete a student and, by cascade, their sessions, answers and states.

        Raises:
            ApiError: 404 ``student_not_found``.
        """
        student = Student.objects.filter(pk=student_id).first()
        if student is None:
            raise ApiError(404, "student_not_found", "Student not found")
        student.delete()
        return Response(status=204)

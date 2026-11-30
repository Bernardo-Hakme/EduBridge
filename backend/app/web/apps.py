"""Django app for the built single-page frontend and the API docs pages."""

from django.apps import AppConfig


class WebConfig(AppConfig):
    """Serves ``frontend/dist`` at ``/`` plus the API docs pages."""

    name = "app.web"
    label = "web"
    verbose_name = "EduBridge web"

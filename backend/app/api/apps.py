"""Django app for the JSON API under ``/api``."""

from django.apps import AppConfig


class ApiConfig(AppConfig):
    """Views, request validation, rendering and error handling for ``/api``."""

    name = "app.api"
    label = "api"
    verbose_name = "EduBridge API"

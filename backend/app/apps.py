"""Django app for the EduBridge domain: models, session service, content, engine."""

from django.apps import AppConfig


class CoreConfig(AppConfig):
    """The ``app`` package: database models and the diagnostic services.

    The content files are validated when Django starts (``ready``), so broken
    content stops the server loudly, as the FastAPI startup hook did.
    """

    name = "app"
    label = "app"
    verbose_name = "EduBridge core"
    default_auto_field = "django.db.models.AutoField"

    def ready(self) -> None:
        """Load and validate the content files (cached for the process)."""
        from app.content.loader import get_content

        get_content()

"""ASGI entry point (optional; the documented server is Gunicorn with WSGI)."""

import os

from django.core.asgi import get_asgi_application

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "edubridge.settings.prod")

application = get_asgi_application()

from app.startup import check_ready  # noqa: E402  (needs configured Django)

check_ready()

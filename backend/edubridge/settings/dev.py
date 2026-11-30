"""Local development: ``python manage.py runserver 8000`` (Vite proxies /api)."""

from edubridge.settings.base import *  # noqa: F403
from edubridge.settings.base import SECRET_KEY

DEBUG = True
# Development only; production refuses to start without DJANGO_SECRET_KEY.
SECRET_KEY = SECRET_KEY or "django-insecure-edubridge-development-only"

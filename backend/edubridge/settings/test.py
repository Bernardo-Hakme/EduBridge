"""pytest and the parity harness (``tests/conftest.py``, ``tests/parity``)."""

from edubridge.settings.base import *  # noqa: F403
from edubridge.settings.base import SECRET_KEY

DEBUG = False
SECRET_KEY = SECRET_KEY or "django-insecure-edubridge-tests-only"

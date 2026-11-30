"""Test-wide setup: a throwaway SQLite file, Django, and an HTTP client.

The environment variables must be set before Django and ``app.config`` load,
so it happens at conftest import time. The developer database in
``backend/data/edubridge.db`` is never touched by tests. The API runs in
API-only mode (no built frontend) unless a test says otherwise; the parity
tests cover both modes.
"""

import os
import tempfile
from collections.abc import Iterator
from pathlib import Path

import pytest

_TEST_DB_DIR = Path(tempfile.mkdtemp(prefix="edubridge-tests-"))
os.environ["DATABASE_URL"] = f"sqlite:///{_TEST_DB_DIR / 'test.db'}"
os.environ["LLM_ENABLED"] = "false"
os.environ["LLM_API_KEY"] = ""
os.environ["FRONTEND_DIST"] = str(_TEST_DB_DIR / "no-frontend-build")
os.environ["DJANGO_SETTINGS_MODULE"] = "edubridge.settings.test"

import django  # noqa: E402

django.setup()

import httpx  # noqa: E402
from django.core.wsgi import get_wsgi_application  # noqa: E402

from app.db import bootstrap_database  # noqa: E402

bootstrap_database(verbosity=0)
application = get_wsgi_application()


def make_client() -> httpx.Client:
    """Return an HTTP client that calls the Django app in-process (WSGI)."""
    return httpx.Client(
        transport=httpx.WSGITransport(app=application), base_url="http://testserver"
    )


@pytest.fixture()
def client() -> Iterator[httpx.Client]:
    """A fresh client (and cookie jar) per test."""
    with make_client() as test_client:
        yield test_client

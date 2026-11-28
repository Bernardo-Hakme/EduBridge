"""Test-wide setup: point the app at a throwaway SQLite file.

The environment variable must be set before ``app.config`` is imported, so it
happens at conftest import time. The developer database in
``backend/data/edubridge.db`` is never touched by tests.
"""

import os
import tempfile
from pathlib import Path

_TEST_DB_DIR = Path(tempfile.mkdtemp(prefix="edubridge-tests-"))
os.environ["DATABASE_URL"] = f"sqlite:///{_TEST_DB_DIR / 'test.db'}"
os.environ["LLM_ENABLED"] = "false"

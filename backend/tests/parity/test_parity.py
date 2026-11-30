"""Replay the recorded FastAPI traffic against the Django backend.

Each variant runs in its own process (fresh database, settings and
deterministic IDs/clock), then every status code, header and body, and the
final database rows, must equal the golden transcript recorded from the
original FastAPI backend (``golden/*.json.gz``).
"""

import subprocess
import sys
from pathlib import Path

import pytest

BACKEND_DIR = Path(__file__).resolve().parents[2]


@pytest.mark.parametrize("variant", ["nodist", "dist"])
def test_django_matches_the_fastapi_recording(variant: str) -> None:
    result = subprocess.run(
        [sys.executable, "-m", "tests.parity.run", "--variant", variant, "--compare"],
        cwd=BACKEND_DIR,
        capture_output=True,
        text=True,
        timeout=600,
    )
    assert result.returncode == 0, result.stdout[-6000:] + result.stderr[-3000:]
    assert "parity ok" in result.stdout

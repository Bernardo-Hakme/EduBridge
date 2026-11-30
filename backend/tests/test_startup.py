"""Startup paths, run as separate processes like on the host.

* ``manage.py migrate`` creates the original schema, adopts a database made by
  the previous (SQLModel) backend without touching rows, and refuses a
  database from another schema version.
* ``python -m app.seed [--reset]`` still works.
* Production settings refuse to start without ``DJANGO_SECRET_KEY``.
* ``deploy/start.sh`` boots Gunicorn and serves the API and the frontend.
"""

import os
import socket
import sqlite3
import subprocess
import sys
import time
from pathlib import Path

import httpx
import pytest

from app.db import SCHEMA_VERSION, schema_statements

BACKEND_DIR = Path(__file__).resolve().parents[1]
REPO_DIR = BACKEND_DIR.parent


def _env(tmp_path: Path, **extra: str) -> dict[str, str]:
    env = {
        **os.environ,
        "DATABASE_URL": f"sqlite:///{tmp_path / 'data' / 'app.db'}",
        "FRONTEND_DIST": str(tmp_path / "no-dist"),
        "STATIC_ROOT": str(tmp_path / "static"),
        "LLM_ENABLED": "false",
        "LLM_API_KEY": "",
        "DJANGO_SETTINGS_MODULE": "edubridge.settings.test",
    }
    env.update(extra)
    return env


def _run(args: list[str], env: dict[str, str]) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, *args],
        cwd=BACKEND_DIR,
        env=env,
        capture_output=True,
        text=True,
        timeout=300,
    )


def _query(path: Path, sql: str) -> list[tuple]:
    connection = sqlite3.connect(path)
    try:
        return connection.execute(sql).fetchall()
    finally:
        connection.close()


def test_migrate_creates_the_original_schema(tmp_path: Path) -> None:
    result = _run(["manage.py", "migrate"], _env(tmp_path))
    assert result.returncode == 0, result.stderr
    database = tmp_path / "data" / "app.db"
    assert _query(database, "PRAGMA user_version") == [(SCHEMA_VERSION,)]
    assert _query(database, "PRAGMA journal_mode") == [("wal",)]
    assert _query(database, "SELECT app, name FROM django_migrations") == [
        ("app", "0001_initial")
    ]
    again = _run(["manage.py", "migrate"], _env(tmp_path))
    assert again.returncode == 0 and "No migrations to apply" in again.stdout


def test_migrate_adopts_a_database_from_the_previous_backend(tmp_path: Path) -> None:
    database = tmp_path / "data" / "app.db"
    database.parent.mkdir()
    old = sqlite3.connect(database)
    for statement in schema_statements():
        old.execute(statement)
    old.execute(f"PRAGMA user_version = {SCHEMA_VERSION}")
    old.execute(
        "INSERT INTO cohort VALUES ('c1', 'Old cohort', 'OLD123', 'DE', "
        "'2026-11-01 10:00:00.000000')"
    )
    old.execute(
        "INSERT INTO student VALUES ('s1', 'c1', 'Old-01', 2, 'de', "
        "'2026-11-01 10:00:01.500000')"
    )
    old.commit()
    old.close()
    before = _query(
        database,
        "SELECT * FROM cohort UNION ALL SELECT id, cohort_id, "
        "alias, age_band, ui_lang FROM student",
    )

    result = _run(["manage.py", "migrate"], _env(tmp_path))
    assert result.returncode == 0, result.stderr
    assert "No migrations to apply" in result.stdout
    after = _query(
        database,
        "SELECT * FROM cohort UNION ALL SELECT id, cohort_id, "
        "alias, age_band, ui_lang FROM student",
    )
    assert after == before
    assert _query(database, "SELECT app, name FROM django_migrations") == [
        ("app", "0001_initial")
    ]

    read = _run(
        [
            "-c",
            "import django; django.setup(); from app.models import Student; "
            "s = Student.objects.get(pk='s1'); "
            "print(s.alias, s.created_at.isoformat(), s.cohort.join_code)",
        ],
        _env(tmp_path),
    )
    assert read.stdout.strip() == "Old-01 2026-11-01T10:00:01.500000+00:00 OLD123"


def test_migrate_refuses_another_schema_version(tmp_path: Path) -> None:
    database = tmp_path / "data" / "app.db"
    database.parent.mkdir()
    old = sqlite3.connect(database)
    old.execute("CREATE TABLE cohort (id VARCHAR PRIMARY KEY)")
    old.execute("PRAGMA user_version = 2")
    old.close()
    result = _run(["manage.py", "migrate"], _env(tmp_path))
    assert result.returncode != 0
    assert "Database schema version 2 != 3" in result.stderr
    assert "python -m app.seed --reset" in result.stderr
    wsgi = _run(["-c", "import edubridge.wsgi"], _env(tmp_path))
    assert wsgi.returncode != 0 and "SchemaMismatchError" in wsgi.stderr


def test_seed_cli_and_reset(tmp_path: Path) -> None:
    env = _env(tmp_path)
    first = _run(["-m", "app.seed"], env)
    assert first.returncode == 0, first.stderr
    assert first.stdout.strip() == (
        "Demo cohort DEMO: created; 12 fictional student(s) added; "
        "12 SIMULATED session(s) added."
    )
    second = _run(["manage.py", "seed"], env)
    assert second.stdout.strip() == (
        "Demo cohort DEMO: already present; 0 fictional student(s) added; "
        "0 SIMULATED session(s) added."
    )
    reset = _run(["-m", "app.seed", "--reset"], env)
    assert reset.returncode == 0, reset.stderr
    assert "created; 12 fictional" in reset.stdout


def test_simulation_cli_still_runs(tmp_path: Path) -> None:
    result = _run(["manage.py", "simulate", "--n", "20"], _env(tmp_path))
    assert result.returncode == 0, result.stderr
    assert "SIMULATED" in result.stdout


def test_production_settings_need_a_secret_key(tmp_path: Path) -> None:
    env = _env(
        tmp_path, DJANGO_SETTINGS_MODULE="edubridge.settings.prod", DJANGO_SECRET_KEY=""
    )
    result = _run(["manage.py", "check"], env)
    assert result.returncode != 0 and "DJANGO_SECRET_KEY" in result.stderr
    env["DJANGO_SECRET_KEY"] = "x" * 50
    assert _run(["manage.py", "check"], env).returncode == 0


def _free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


@pytest.mark.skipif(sys.platform == "win32", reason="Gunicorn needs a POSIX host")
def test_start_script_boots_gunicorn(tmp_path: Path) -> None:
    dist = tmp_path / "dist"
    (dist / "assets").mkdir(parents=True)
    (dist / "index.html").write_text("<!doctype html><title>EduBridge</title>")
    (dist / "assets" / "app.js").write_text("console.log(1);\n")
    port = _free_port()
    env = _env(
        tmp_path,
        FRONTEND_DIST=str(dist),
        DJANGO_SETTINGS_MODULE="edubridge.settings.prod",
        DJANGO_SECRET_KEY="s" * 50,
        GUNICORN_BIND=f"127.0.0.1:{port}",
        GUNICORN_WORKERS="2",
        VENV_DIR=str(Path(sys.executable).parent.parent),
    )
    process = subprocess.Popen(
        [str(REPO_DIR / "deploy" / "start.sh")],
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
    )
    base = f"http://127.0.0.1:{port}"
    try:
        for _ in range(100):
            try:
                health = httpx.get(f"{base}/api/health", timeout=1)
                break
            except httpx.TransportError:
                time.sleep(0.2)
        else:
            pytest.fail("Gunicorn did not start")
        assert health.status_code == 200 and health.json()["status"] == "ok"
        assert health.headers["content-type"] == "application/json"

        head = httpx.head(f"{base}/api/health")
        assert head.status_code == 404 and head.content == b""  # frontend mounted

        missing = httpx.get(f"{base}/api/nope")
        assert missing.json()["error"]["code"] == "not_found"

        page = httpx.get(f"{base}/some/client/route")
        assert page.status_code == 200 and "EduBridge" in page.text

        cohort = httpx.post(f"{base}/api/cohorts", json={"name": "Boot test"})
        assert cohort.status_code == 201

        assert (tmp_path / "static" / "assets" / "app.js").exists()  # collectstatic
        assert (tmp_path / "data" / "app.db").exists()  # migrate
    finally:
        process.terminate()
        output, _ = process.communicate(timeout=30)
    assert process.returncode == 0, output
    assert "Booting worker" in output

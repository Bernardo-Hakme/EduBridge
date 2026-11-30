"""Database lifecycle: schema-version guard, table creation and SQLite helpers.

The schema is unchanged from the SQLModel backend (schema version 3, stored in
``PRAGMA user_version``). Django manages it through migration ``0001_initial``,
which runs the exact original DDL. A database created by the old backend is
adopted without touching its data: its tables are recorded as migrated
(``migrate --fake``). A database from another schema version stops startup
with reset instructions, as before.

Every SQLite connection enables foreign keys (needed for ``ON DELETE
CASCADE``) and WAL journaling (``DATABASES.OPTIONS.init_command``).
"""

from __future__ import annotations

import contextlib
from collections.abc import Iterator
from pathlib import Path

import dj_database_url

SCHEMA_VERSION = 3
APP_TABLES = ("cohort", "student", "testsession", "answer", "skillstate")
SCHEMA_SQL = Path(__file__).resolve().parent / "migrations" / "schema_v3.sql"
# Tables that do not count as "an existing schema" for the version check.
BOOKKEEPING_TABLES = {"django_migrations"}


class SchemaMismatchError(RuntimeError):
    """Raised when an existing database was created by another schema version."""


def mismatch_message(version: int) -> str:
    """Return the error text for a database with schema ``version``."""
    return (
        f"Database schema version {version} != {SCHEMA_VERSION}. The local "
        "database holds demo data only: stop the server, then run "
        "`python -m app.seed --reset` (or delete backend/data/edubridge.db)."
    )


def sqlite_file(database_url: str) -> Path | None:
    """Return the database file for a file-backed SQLite URL, else ``None``."""
    config = dj_database_url.parse(database_url)
    name = str(config.get("NAME") or "")
    if config["ENGINE"] != "django.db.backends.sqlite3" or name in ("", ":memory:"):
        return None
    return Path(name)


def ensure_sqlite_parent(database_url: str) -> None:
    """Create the parent folder of a file-backed SQLite database."""
    path = sqlite_file(database_url)
    if path is not None:
        path.parent.mkdir(parents=True, exist_ok=True)


def schema_statements(tables: tuple[str, ...] = APP_TABLES) -> list[str]:
    """Return the original DDL statements (tables and indexes) for ``tables``."""
    text = "\n".join(
        line
        for line in SCHEMA_SQL.read_text().splitlines()
        if not line.startswith("--")
    )
    statements = [part.strip() for part in text.split(";") if part.strip()]
    wanted = []
    for statement in statements:
        words = statement.split()
        if words[:2] == ["CREATE", "TABLE"]:
            table = words[2]
        else:  # CREATE [UNIQUE] INDEX name ON table (...)
            table = words[words.index("ON") + 1]
        if table in tables:
            wanted.append(statement)
    return wanted


def check_schema_version(cursor) -> int:
    """Raise :class:`SchemaMismatchError` for a schema from another version.

    Args:
        cursor: A DB-API cursor (``sqlite3`` or a Django cursor) on SQLite.

    Returns:
        int: The stored ``user_version`` (0 for a new, empty database).
    """
    cursor.execute(
        "SELECT name FROM sqlite_master WHERE type = 'table' "
        "AND name NOT LIKE 'sqlite_%'"
    )
    tables = {row[0] for row in cursor.fetchall()} - BOOKKEEPING_TABLES
    cursor.execute("PRAGMA user_version")
    version = cursor.fetchone()[0]
    if tables and version != SCHEMA_VERSION:
        raise SchemaMismatchError(mismatch_message(version))
    return version


@contextlib.contextmanager
def exclusive(lock_path: Path | None) -> Iterator[None]:
    """Serialize database setup across processes (Gunicorn workers, systemd).

    Uses an ``flock`` on ``<database>.lock``; on platforms without ``fcntl``
    (Windows development) it does nothing.
    """
    if lock_path is None:
        yield
        return
    try:
        import fcntl
    except ImportError:
        yield
        return
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    with open(lock_path, "a") as handle:
        fcntl.flock(handle, fcntl.LOCK_EX)
        try:
            yield
        finally:
            fcntl.flock(handle, fcntl.LOCK_UN)


def lock_file(connection) -> Path | None:
    """Return the lock file next to a file-backed SQLite database."""
    name = str(connection.settings_dict.get("NAME") or "")
    if connection.vendor != "sqlite" or name in ("", ":memory:"):
        return None
    return Path(f"{name}.lock")


def prepare_database(connection) -> None:
    """Check the schema version and adopt tables created by the old backend.

    A database created by the SQLModel backend (version 3, not yet known to
    Django) gets any missing table created from the original DDL and
    ``0001_initial`` recorded as applied, without running it. No row is
    touched.

    Raises:
        SchemaMismatchError: If tables exist but ``user_version`` differs.
    """
    from django.db.migrations.recorder import MigrationRecorder

    with connection.cursor() as cursor:
        check_schema_version(cursor)
        existing = set(connection.introspection.table_names(cursor))
    present = [table for table in APP_TABLES if table in existing]
    recorder = MigrationRecorder(connection)
    if not present or ("app", "0001_initial") in recorder.applied_migrations():
        return
    missing = tuple(table for table in APP_TABLES if table not in existing)
    with connection.cursor() as cursor:
        for statement in schema_statements(missing):
            cursor.execute(statement)
    recorder.record_applied("app", "0001_initial")


def stamp_schema_version(connection) -> None:
    """Store :data:`SCHEMA_VERSION` in ``PRAGMA user_version`` once tables exist."""
    with connection.cursor() as cursor:
        existing = set(connection.introspection.table_names(cursor))
        if set(APP_TABLES) <= existing:
            cursor.execute(f"PRAGMA user_version = {SCHEMA_VERSION}")


def bootstrap_database(verbosity: int = 0, using: str = "default") -> None:
    """Create or adopt the tables, refusing databases from another version.

    Runs ``migrate`` (see ``app/management/commands/migrate.py``): a new
    database gets the original DDL and the schema-version stamp, an old one is
    adopted as is.

    Raises:
        SchemaMismatchError: If tables exist but ``user_version`` differs.
    """
    from django.core.management import call_command

    call_command("migrate", database=using, interactive=False, verbosity=verbosity)

"""SQLModel engine and database lifecycle helpers.

Every SQLite connection enables foreign keys (needed for ``ON DELETE CASCADE``)
and WAL journaling. There are no migrations: the schema version is stored in
``PRAGMA user_version`` and a mismatch stops startup with reset instructions.
"""

from pathlib import Path

from sqlalchemy import event, inspect
from sqlalchemy.engine import Engine, make_url
from sqlmodel import Session, SQLModel, create_engine

from app.config import settings

SCHEMA_VERSION = 2


class SchemaMismatchError(RuntimeError):
    """Raised when an existing database was created by another schema version."""


def _ensure_sqlite_parent(database_url: str) -> None:
    """Create the parent folder for a file-backed SQLite database.

    Args:
        database_url: SQLAlchemy database URL.

    Returns:
        None.

    Raises:
        ValueError: If the URL cannot be parsed.
    """
    url = make_url(database_url)
    if url.drivername.startswith("sqlite") and url.database not in (
        None,
        "",
        ":memory:",
    ):
        Path(url.database).parent.mkdir(parents=True, exist_ok=True)


def _is_sqlite(database_url: str) -> bool:
    """Return whether ``database_url`` points at SQLite."""
    return make_url(database_url).drivername.startswith("sqlite")


def sqlite_file(database_url: str) -> Path | None:
    """Return the database file for a file-backed SQLite URL, else ``None``."""
    url = make_url(database_url)
    if not url.drivername.startswith("sqlite") or url.database in (
        None,
        "",
        ":memory:",
    ):
        return None
    return Path(url.database)


def make_engine(database_url: str) -> Engine:
    """Create an engine; SQLite connections get the foreign-key and WAL pragmas.

    Args:
        database_url: SQLAlchemy database URL.

    Returns:
        Engine: Configured SQLAlchemy engine.
    """
    _ensure_sqlite_parent(database_url)
    sqlite = _is_sqlite(database_url)
    new_engine = create_engine(
        database_url,
        connect_args={"check_same_thread": False} if sqlite else {},
    )
    if sqlite:

        @event.listens_for(new_engine, "connect")
        def _sqlite_pragmas(dbapi_connection, _record) -> None:
            """Enable foreign keys and WAL on each new SQLite connection."""
            cursor = dbapi_connection.cursor()
            cursor.execute("PRAGMA foreign_keys=ON")
            cursor.execute("PRAGMA journal_mode=WAL")
            cursor.close()

    return new_engine


engine = make_engine(settings.database_url)


def get_session():
    """Yield a short-lived SQLModel session for a request.

    Yields:
        Session: An active database session, closed after the request.

    Raises:
        SQLAlchemyError: Propagates connection or query failures.
    """
    with Session(engine) as session:
        yield session


def create_db_and_tables(target: Engine | None = None) -> None:
    """Create missing tables, refusing databases from another schema version.

    Args:
        target: Engine to use; defaults to the application engine.

    Returns:
        None.

    Raises:
        SchemaMismatchError: If tables exist but ``user_version`` differs.
        SQLAlchemyError: If table creation fails.
    """
    from app import models  # noqa: F401

    target = target or engine
    with target.connect() as connection:
        tables = inspect(connection).get_table_names()
        version = connection.exec_driver_sql("PRAGMA user_version").scalar()
    if tables and version != SCHEMA_VERSION:
        raise SchemaMismatchError(
            f"Database schema version {version} != {SCHEMA_VERSION}. The local "
            "database holds demo data only: stop the server, then run "
            "`python -m app.seed --reset` (or delete backend/data/edubridge.db)."
        )
    SQLModel.metadata.create_all(target)
    with target.begin() as connection:
        connection.exec_driver_sql(f"PRAGMA user_version = {SCHEMA_VERSION}")

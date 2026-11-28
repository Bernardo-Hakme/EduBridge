"""SQLModel engine and database lifecycle helpers."""

from pathlib import Path

from sqlalchemy.engine import make_url
from sqlmodel import Session, SQLModel, create_engine

from app.config import settings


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


_ensure_sqlite_parent(settings.database_url)
engine = create_engine(
    settings.database_url,
    connect_args=(
        {"check_same_thread": False}
        if settings.database_url.startswith("sqlite")
        else {}
    ),
)


def get_session():
    """Yield a short-lived SQLModel session for a request.

    Yields:
        Session: An active database session, closed after the request.

    Raises:
        SQLAlchemyError: Propagates connection or query failures.
    """
    with Session(engine) as session:
        yield session


def create_db_and_tables() -> None:
    """Create any missing SQLModel tables during application startup.

    Returns:
        None.

    Raises:
        SQLAlchemyError: If table creation fails.
    """
    from app import models  # noqa: F401

    SQLModel.metadata.create_all(engine)

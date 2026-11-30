"""Startup work for the web server: the FastAPI ``lifespan`` equivalent.

When the WSGI/ASGI application is created, the content is already validated
(``CoreConfig.ready``); this creates missing tables and refuses a database from
another schema version, so ``uvicorn``-style "just start it" keeps working.
``manage.py migrate`` does the same explicitly (systemd ``ExecStartPre``).
"""

from app.db import bootstrap_database


def check_ready() -> None:
    """Create or adopt the database tables; raise on a schema mismatch.

    Raises:
        SchemaMismatchError: If the database comes from another schema version.
    """
    bootstrap_database(verbosity=0)

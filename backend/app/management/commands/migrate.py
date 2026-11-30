"""``manage.py migrate`` with the schema-version guard and old-database adoption.

Before Django's own ``migrate``: refuse a database from another schema version
(same message as before) and adopt tables created by the SQLModel backend.
Afterwards: stamp ``PRAGMA user_version``. The steps run under a file lock so
parallel starts (systemd ``ExecStartPre`` and Gunicorn workers) do not race.
"""

from pathlib import Path

from django.core.management.commands.migrate import Command as MigrateCommand
from django.db import connections

from app.db import (
    exclusive,
    lock_file,
    prepare_database,
    stamp_schema_version,
)


class Command(MigrateCommand):
    """Django's migrate plus EduBridge's schema-version handling (SQLite)."""

    def handle(self, *args, **options):
        """Prepare, migrate and stamp the database named by ``--database``."""
        connection = connections[options["database"]]
        if connection.vendor != "sqlite":
            return super().handle(*args, **options)
        name = str(connection.settings_dict.get("NAME") or "")
        if name and name != ":memory:":
            Path(name).parent.mkdir(parents=True, exist_ok=True)
        with exclusive(lock_file(connection)):
            prepare_database(connection)
            result = super().handle(*args, **options)
            stamp_schema_version(connection)
        return result

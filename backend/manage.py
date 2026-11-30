#!/usr/bin/env python
"""Django's command-line utility (run from ``backend/``).

Common commands::

    python manage.py runserver 8000   # development API on :8000
    python manage.py migrate          # create or adopt the database tables
    python manage.py seed [--reset]   # fictional demo cohort (also: python -m app.seed)
    python manage.py simulate         # engine simulation (also: python -m app.sim)
"""

import os
import sys


def main() -> None:
    """Run a management command with the development settings by default."""
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "edubridge.settings.dev")
    from django.core.management import execute_from_command_line

    execute_from_command_line(sys.argv)


if __name__ == "__main__":
    main()

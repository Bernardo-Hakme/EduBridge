"""WSGI entry point: ``gunicorn edubridge.wsgi`` (production settings by default).

Before serving, the database is checked: a schema from another version stops
startup with reset instructions, as before. Run ``manage.py migrate`` (the
systemd unit does it in ``ExecStartPre``) to create or adopt the tables.
"""

import os

from django.core.wsgi import get_wsgi_application

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "edubridge.settings.prod")

application = get_wsgi_application()

from app.startup import check_ready  # noqa: E402  (needs configured Django)

check_ready()

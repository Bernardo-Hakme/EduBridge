"""Settings modules: ``base`` plus one module per environment.

* ``dev``: ``manage.py`` default; debug on, insecure fixed secret key.
* ``prod``: WSGI/ASGI default (Gunicorn, systemd); needs ``DJANGO_SECRET_KEY``.
* ``test``: pytest and the parity harness.

Pick one with ``DJANGO_SETTINGS_MODULE=edubridge.settings.<name>``. Every
application setting still comes from ``app.config.settings`` (environment
variables and the repository ``.env`` file), so the variables documented in
``.env.example`` keep their meaning.
"""

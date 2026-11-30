"""Gunicorn settings for EduBridge (``gunicorn -c deploy/gunicorn.conf.py``).

Every value can be overridden with an environment variable (for example in
the systemd unit or ``.env``-style ``EnvironmentFile``). Gunicorn changes into
``backend/`` first, so the relative ``DATABASE_URL`` and the repository
``.env`` resolve exactly as with ``manage.py``.
"""

import os
from pathlib import Path

REPO_DIR = Path(__file__).resolve().parent.parent

wsgi_app = "edubridge.wsgi:application"
chdir = str(REPO_DIR / "backend")
raw_env = [
    "DJANGO_SETTINGS_MODULE="
    + os.environ.get("DJANGO_SETTINGS_MODULE", "edubridge.settings.prod")
]

bind = os.environ.get("GUNICORN_BIND", "127.0.0.1:8000")
# Threaded workers keep HTTP keep-alive (as uvicorn did) and let a slow
# optional LLM call (3 s timeout) wait without blocking other requests.
# SQLite in WAL mode serializes writers; a few workers are plenty.
worker_class = "gthread"
workers = int(os.environ.get("GUNICORN_WORKERS", "2"))
threads = int(os.environ.get("GUNICORN_THREADS", "4"))
keepalive = 5
timeout = int(os.environ.get("GUNICORN_TIMEOUT", "30"))
graceful_timeout = 20

# Trust X-Forwarded-Proto/For only from the local reverse proxy.
forwarded_allow_ips = os.environ.get("GUNICORN_FORWARDED_ALLOW_IPS", "127.0.0.1,::1")

accesslog = "-"
errorlog = "-"
loglevel = os.environ.get("GUNICORN_LOG_LEVEL", "info")

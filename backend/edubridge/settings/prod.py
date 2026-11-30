"""Production on a Linux host: Gunicorn behind Nginx, managed by systemd.

Needs ``DJANGO_SECRET_KEY`` (``deploy/setup.sh`` writes one into ``.env``).
Gunicorn trusts ``X-Forwarded-Proto`` from the local proxy (its
``forwarded_allow_ips`` default), so redirects keep the client's scheme, as
uvicorn's proxy-header handling did.
"""

from django.core.exceptions import ImproperlyConfigured

from edubridge.settings.base import *  # noqa: F403
from edubridge.settings.base import SECRET_KEY

DEBUG = False
if not SECRET_KEY:
    raise ImproperlyConfigured(
        "Set DJANGO_SECRET_KEY in the environment or .env "
        "(deploy/setup.sh generates one)."
    )

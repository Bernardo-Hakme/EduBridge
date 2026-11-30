"""Settings shared by every environment.

The API must behave exactly like the original FastAPI backend, so this module
leaves out Django features that would add headers, cookies or HTML pages
(security/CSRF/session middleware, ``contrib.auth``, admin) and configures DRF
to render one JSON shape with no content negotiation, authentication or
throttling. There are no user accounts; see ``docs/API.md``.
"""

import dj_database_url

from app.config import BACKEND_DIR
from app.config import settings as app_settings

BASE_DIR = BACKEND_DIR

SECRET_KEY = app_settings.django_secret_key
DEBUG = False
ALLOWED_HOSTS = [
    host.strip()
    for host in app_settings.django_allowed_hosts.split(",")
    if host.strip()
]

INSTALLED_APPS = [
    "django.contrib.staticfiles",
    "rest_framework",
    "app.apps.CoreConfig",
    "app.api.apps.ApiConfig",
    "app.web.apps.WebConfig",
]

MIDDLEWARE = [
    "app.middleware.ResponseParityMiddleware",
    "app.middleware.JsonExceptionMiddleware",
]

# Deliberately absent: SecurityMiddleware (W001), XFrameOptionsMiddleware (W002)
# and CsrfViewMiddleware (W003). They would add response headers and reject
# cross-site POSTs, which the API never did. There are no logins or cookies
# worth forging (the session cookie only names a pseudonymous diagnostic).
# Add HSTS/framing headers at the TLS proxy if a deployment needs them.
SILENCED_SYSTEM_CHECKS = ["security.W001", "security.W002", "security.W003"]

ROOT_URLCONF = "edubridge.urls"
WSGI_APPLICATION = "edubridge.wsgi.application"
ASGI_APPLICATION = "edubridge.asgi.application"
TEMPLATES: list[dict] = []

_database = dj_database_url.parse(app_settings.database_url)
if _database["ENGINE"] == "django.db.backends.sqlite3":
    # Same pragmas as before: enforced foreign keys (ON DELETE CASCADE) and WAL.
    _database.setdefault("OPTIONS", {})["init_command"] = (
        "PRAGMA foreign_keys=ON; PRAGMA journal_mode=WAL"
    )
DATABASES = {"default": _database}
DEFAULT_AUTO_FIELD = "django.db.models.AutoField"

# Timestamps are stored as naive UTC text and read back as aware UTC values.
USE_TZ = True
TIME_ZONE = "UTC"
USE_I18N = False
LANGUAGE_CODE = "en"

# The FastAPI backend had no request size limits and no slash redirects of
# Django's kind (app.web.routing reproduces Starlette's redirect_slashes).
APPEND_SLASH = False
DATA_UPLOAD_MAX_MEMORY_SIZE = None
DATA_UPLOAD_MAX_NUMBER_FIELDS = None

# ``collectstatic`` publishes the built frontend (frontend/dist) into
# STATIC_ROOT so a reverse proxy can serve it; see deploy/nginx/edubridge.conf.
# The app itself serves frontend/dist at "/" (app.web.spa), as before.
STATIC_URL = "/static/"
STATIC_ROOT = app_settings.static_root_path
FRONTEND_DIST = app_settings.frontend_dist_path
STATICFILES_DIRS = [FRONTEND_DIST] if FRONTEND_DIST.is_dir() else []
STATICFILES_FINDERS = ["django.contrib.staticfiles.finders.FileSystemFinder"]

REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": [],
    "DEFAULT_PERMISSION_CLASSES": ["rest_framework.permissions.AllowAny"],
    "DEFAULT_THROTTLE_CLASSES": [],
    "UNAUTHENTICATED_USER": None,
    "UNAUTHENTICATED_TOKEN": None,
    "DEFAULT_RENDERER_CLASSES": ["app.api.renderers.CompactJSONRenderer"],
    "DEFAULT_PARSER_CLASSES": [],
    "DEFAULT_CONTENT_NEGOTIATION_CLASS": "app.api.negotiation.JSONOnlyNegotiation",
    "EXCEPTION_HANDLER": "app.api.exceptions.exception_handler",
    "URL_FORMAT_OVERRIDE": None,
    "DEFAULT_METADATA_CLASS": None,
    "DEFAULT_SCHEMA_CLASS": None,
    "DEFAULT_VERSIONING_CLASS": None,
}

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "plain": {"format": "%(asctime)s %(levelname)s %(name)s: %(message)s"},
    },
    "handlers": {"console": {"class": "logging.StreamHandler", "formatter": "plain"}},
    "root": {"handlers": ["console"], "level": "INFO"},
    "loggers": {
        # A 500 is logged once by app.api.exceptions, not again by Django.
        "django.request": {"level": "CRITICAL"},
        "httpx": {"level": "WARNING"},
    },
}

"""Root URL table.

``/api/...`` is the JSON API, then the API docs pages. Without a built
frontend, ``/`` answers with a short JSON message; with one, the built
frontend is served at ``/``. The last pattern catches everything else (see
``app.web.routing``).
"""

from django.urls import include, path, re_path

from app.web import docs
from app.web.routing import FALLBACK_URL_NAME, api_root, frontend_dist, not_matched

urlpatterns = [
    path("openapi.json", docs.openapi_json, name="openapi"),
    path("docs", docs.swagger_ui, name="swagger-ui"),
    path("docs/oauth2-redirect", docs.swagger_ui_redirect, name="swagger-ui-redirect"),
    path("redoc", docs.redoc, name="redoc"),
    path("api/", include("app.api.urls")),
]
if frontend_dist() is None:
    urlpatterns.append(path("", api_root, name="api-root"))
urlpatterns.append(re_path(r"^", not_matched, name=FALLBACK_URL_NAME))

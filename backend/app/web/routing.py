"""What happens to requests no API route fully matches (FastAPI's router rules).

* With a built frontend (``frontend/dist``): it is mounted at ``/`` and gets
  every such request, including wrong-method requests to API paths (so
  ``HEAD /api/health`` is a 404 there, as before).
* Without it: a wrong method on a known path is a 405, an unknown path
  redirects (307) to the same path with or without the trailing slash when
  that one exists, and anything else is a 404.
"""

from __future__ import annotations

from pathlib import Path

from django.conf import settings
from django.http import HttpRequest, HttpResponse
from django.urls import Resolver404, resolve

from app.api.exceptions import http_error_response

FALLBACK_URL_NAME = "fallback"


def frontend_dist() -> Path | None:
    """Return the built frontend folder, or ``None`` in API-only mode."""
    dist = Path(settings.FRONTEND_DIST)
    return dist if dist.is_dir() else None


def method_not_allowed(request: HttpRequest) -> HttpResponse:
    """A known path with an unsupported method."""
    dist = frontend_dist()
    if dist is not None:
        from app.web.spa import spa_response

        return spa_response(request, dist)
    return http_error_response(405)


def _slash_redirect(request: HttpRequest) -> HttpResponse | None:
    """Starlette's ``redirect_slashes``: try the path with/without the slash."""
    path = request.path_info
    if path == "/":
        return None
    other = path.rstrip("/") if path.endswith("/") else path + "/"
    try:
        match = resolve(other or "/")
    except Resolver404:
        return None
    if match.url_name == FALLBACK_URL_NAME or not other:
        return None
    host = request.META.get("HTTP_HOST") or (
        f"{request.META.get('SERVER_NAME')}:{request.META.get('SERVER_PORT')}"
    )
    url = f"{request.scheme}://{host}{request.META.get('SCRIPT_NAME', '')}{other}"
    query = request.META.get("QUERY_STRING", "")
    if query:
        url += f"?{query}"
    from urllib.parse import quote

    response = HttpResponse(status=307)
    del response["Content-Type"]
    response["Location"] = quote(url, safe=":/%#?=@[]!$&'()*+,;")
    return response


def not_matched(request: HttpRequest, *args, **kwargs) -> HttpResponse:
    """Catch-all view for paths no other URL pattern matches."""
    dist = frontend_dist()
    if dist is not None:
        from app.web.spa import spa_response

        return spa_response(request, dist)
    return _slash_redirect(request) or http_error_response(404)


def api_root(request: HttpRequest) -> HttpResponse:
    """``GET /`` in API-only mode: point developers at the Vite dev server."""
    if request.method != "GET":
        return method_not_allowed(request)
    from app.api.renderers import dump_json

    return HttpResponse(
        dump_json({"message": "EduBridge API is running; start Vite on port 5173."}),
        content_type="application/json",
    )

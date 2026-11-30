"""``/openapi.json``, ``/docs``, ``/docs/oauth2-redirect`` and ``/redoc``.

The pages and the OpenAPI document are the FastAPI backend's own, saved
byte for byte before the migration (``app/api/static_docs``), so the API
description and the Swagger UI/ReDoc pages are unchanged. Update
``openapi.json`` together with ``app/schemas.py`` and ``docs/API.md`` when the
API changes.
"""

from functools import cache
from pathlib import Path

from django.http import HttpRequest, HttpResponse

from app.web.routing import method_not_allowed

DOCS_DIR = Path(__file__).resolve().parents[1] / "api" / "static_docs"
PAGES = {
    "openapi.json": "application/json",
    "docs.html": "text/html; charset=utf-8",
    "oauth2-redirect.html": "text/html; charset=utf-8",
    "redoc.html": "text/html; charset=utf-8",
}


@cache
def _page(name: str) -> bytes:
    return (DOCS_DIR / name).read_bytes()


def _serve(name: str):
    def view(request: HttpRequest) -> HttpResponse:
        if request.method not in ("GET", "HEAD"):
            return method_not_allowed(request)
        return HttpResponse(_page(name), content_type=PAGES[name])

    view.__name__ = name.replace(".", "_").replace("-", "_")
    view.__doc__ = f"Serve the saved ``{name}``."
    return view


openapi_json = _serve("openapi.json")
swagger_ui = _serve("docs.html")
swagger_ui_redirect = _serve("oauth2-redirect.html")
redoc = _serve("redoc.html")

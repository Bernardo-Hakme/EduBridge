"""Base class for API views: FastAPI's method handling and no extra headers.

* Only the methods a view defines are allowed. ``HEAD`` and ``OPTIONS`` are
  not added implicitly (FastAPI routes had neither); other methods go to
  :func:`app.web.routing.method_not_allowed` (405, or the built frontend when
  it is served).
* DRF's ``Allow``/``Vary`` response headers are not sent.
"""

from typing import Any

from django.http import HttpRequest, HttpResponseBase
from rest_framework.request import Request
from rest_framework.views import APIView

from app.web import routing


class ApiView(APIView):
    """An ``APIView`` that behaves like a FastAPI route."""

    http_method_names: list[str] = []

    def setup(self, request: HttpRequest, *args: Any, **kwargs: Any) -> None:
        """Store the request without Django's implicit ``head = get``."""
        self.request = request
        self.args = args
        self.kwargs = kwargs

    @property
    def default_response_headers(self) -> dict[str, str]:
        """Send no ``Allow``/``Vary`` headers."""
        return {}

    def http_method_not_allowed(
        self, request: Request | HttpRequest, *args: Any, **kwargs: Any
    ) -> HttpResponseBase:
        """Answer an unsupported method like the FastAPI router did."""
        django_request = request._request if isinstance(request, Request) else request
        return routing.method_not_allowed(django_request)

"""Response details the FastAPI/Starlette stack produced and Django does not.

* ``Content-Length`` on every response with a body (not on 1xx/204/304).
* ``HEAD`` responses keep their headers (including the full length) but no
  body, whatever the WSGI server does.
* Exceptions outside DRF views become the JSON error shape (500
  ``internal_error``), never Django's HTML error pages.
* ``DJANGO_ALLOWED_HOSTS`` (default ``*``, as before) is enforced with a JSON
  400 when set.
"""

from collections.abc import Callable

from django.conf import settings
from django.core.exceptions import DisallowedHost
from django.http import HttpRequest, HttpResponseBase

from app.api.exceptions import http_error_response, response_for


class ResponseParityMiddleware:
    """Add ``Content-Length`` and strip ``HEAD`` bodies."""

    def __init__(self, get_response: Callable[[HttpRequest], HttpResponseBase]):
        self.get_response = get_response

    def __call__(self, request: HttpRequest) -> HttpResponseBase:
        if settings.ALLOWED_HOSTS != ["*"]:
            try:
                request.get_host()
            except DisallowedHost:
                return self._finish(request, http_error_response(400))
        return self._finish(request, self.get_response(request))

    @staticmethod
    def _finish(request: HttpRequest, response: HttpResponseBase) -> HttpResponseBase:
        if response.streaming:
            return response
        status = response.status_code
        if "Content-Length" not in response and not (
            status < 200 or status in (204, 304)
        ):
            response["Content-Length"] = str(len(response.content))
        if request.method == "HEAD":
            response.content = b""
        return response


class JsonExceptionMiddleware:
    """Render exceptions raised outside DRF views in the shared error shape."""

    def __init__(self, get_response: Callable[[HttpRequest], HttpResponseBase]):
        self.get_response = get_response

    def __call__(self, request: HttpRequest) -> HttpResponseBase:
        return self.get_response(request)

    def process_exception(
        self, request: HttpRequest, exception: Exception
    ) -> HttpResponseBase:
        """Return the JSON error response (and log unexpected errors)."""
        del request
        return response_for(exception)

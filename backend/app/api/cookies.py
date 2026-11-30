"""The ``edubridge_session`` cookie, formatted exactly as before.

Without accounts, a browser remembers its latest session in an ``HttpOnly``
cookie that holds only the session ID (random UUID), scoped to ``/api``.
Attributes and their formatting match Starlette's ``set_cookie`` /
``delete_cookie`` (``SameSite=lax``; deletion writes ``expires=<now>`` and
``Max-Age=0``).
"""

from http.cookies import Morsel, SimpleCookie

from app.config import settings

SESSION_COOKIE = "edubridge_session"
COOKIE_PATH = "/api"


def _morsel(
    value: str,
    *,
    max_age: int,
    expires: int | None = None,
    httponly: bool = False,
    secure: bool = False,
) -> Morsel:
    cookie: SimpleCookie = SimpleCookie()
    cookie[SESSION_COOKIE] = value
    morsel = cookie[SESSION_COOKIE]
    morsel["max-age"] = max_age
    if expires is not None:
        morsel["expires"] = expires
    morsel["path"] = COOKIE_PATH
    if secure:
        morsel["secure"] = True
    if httponly:
        morsel["httponly"] = True
    morsel["samesite"] = "lax"
    return morsel


def session_cookie(session_id: str) -> Morsel:
    """Remember ``session_id`` in this browser for ``SESSION_COOKIE_HOURS``."""
    return _morsel(
        session_id,
        max_age=settings.session_cookie_hours * 3600,
        httponly=True,
        secure=settings.session_cookie_secure,
    )


def cleared_session_cookie() -> Morsel:
    """Forget the remembered session in this browser."""
    return _morsel("", max_age=0, expires=0)


def set_cookie_header(morsel: Morsel) -> str:
    """Return the ``Set-Cookie`` header value for ``morsel``."""
    return morsel.OutputString()

"""Application errors rendered as ``{"error": {"code", "message"}}``."""


class ApiError(Exception):
    """An error with an HTTP status, a stable machine code and a message.

    Args:
        status_code: HTTP status to return.
        code: Stable snake_case identifier clients can branch on.
        message: Human-readable explanation.
        headers: Extra response headers (for example a cookie to clear).
    """

    def __init__(
        self,
        status_code: int,
        code: str,
        message: str,
        headers: dict[str, str] | None = None,
    ) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.code = code
        self.message = message
        self.headers = headers or {}

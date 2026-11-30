"""Serve the built frontend (``frontend/dist``) like Starlette's ``StaticFiles``.

Behavior kept from the FastAPI backend's ``SPAStaticFiles`` mount at ``/``:

* ``GET``/``HEAD`` only (other methods: 405 in the error shape).
* Files are served with ``Content-Type`` (``; charset=utf-8`` for ``text/*``),
  ``Content-Length``, ``Last-Modified``, an ``ETag`` of ``md5("mtime-size")``
  and ``Accept-Ranges: bytes``; ``If-None-Match``/``If-Modified-Since`` give
  304, ``Range``/``If-Range`` give 206 (single or multipart), 416 or 400.
* A directory with ``index.html`` serves it (redirecting to add a trailing
  slash); a missing path serves ``index.html`` so client-side routes work,
  except under ``api`` where it is a JSON 404.
"""

from __future__ import annotations

import errno
import hashlib
import os
import re
import stat
from email.utils import formatdate, parsedate
from mimetypes import guess_type
from pathlib import Path
from secrets import token_hex
from urllib.parse import quote

from django.http import HttpRequest, HttpResponse

from app.api.exceptions import HttpError, response_for

RANGE_PATTERN = re.compile(r"(\d*)-(\d*)")
NOT_MODIFIED_HEADERS = (
    "cache-control",
    "content-location",
    "date",
    "etag",
    "expires",
    "vary",
)


class _MalformedRange(Exception):
    def __init__(self, content: str = "Malformed range header.") -> None:
        self.content = content


class _RangeNotSatisfiable(Exception):
    def __init__(self, max_size: int) -> None:
        self.max_size = max_size


def _plain_text(content: str, status: int, headers: dict[str, str] | None = None):
    response = HttpResponse(
        content.encode("utf-8"), status=status, content_type="text/plain; charset=utf-8"
    )
    for name, value in (headers or {}).items():
        response[name] = value
    return response


def _lookup(directory: Path, path: str) -> tuple[str, os.stat_result | None]:
    """Return ``(full path, stat)`` for ``path`` inside ``directory``."""
    joined = os.path.join(directory, path)
    full_path = os.path.realpath(joined)
    root = os.path.realpath(directory)
    if os.path.commonpath([full_path, root]) != str(root):
        return "", None  # do not leave the directory
    try:
        return full_path, os.stat(full_path)
    except (FileNotFoundError, NotADirectoryError):
        return "", None


def _media_type(path: str) -> str:
    media_type = guess_type(path)[0] or "text/plain"
    if media_type.startswith("text/") and "charset=" not in media_type.lower():
        media_type += "; charset=utf-8"
    return media_type


def _stat_headers(path: str, stat_result: os.stat_result) -> dict[str, str]:
    etag_base = f"{stat_result.st_mtime}-{stat_result.st_size}"
    etag = hashlib.md5(etag_base.encode(), usedforsecurity=False).hexdigest()
    return {
        "content-type": _media_type(path),
        "accept-ranges": "bytes",
        "content-length": str(stat_result.st_size),
        "last-modified": formatdate(stat_result.st_mtime, usegmt=True),
        "etag": f'"{etag}"',
    }


def _is_not_modified(headers: dict[str, str], request: HttpRequest) -> bool:
    if_none_match = request.headers.get("If-None-Match")
    if if_none_match is not None:
        if headers["etag"] in [tag.strip(" W/") for tag in if_none_match.split(",")]:
            return True
    if_modified_since = request.headers.get("If-Modified-Since")
    if if_modified_since is not None:
        since = parsedate(if_modified_since)
        modified = parsedate(headers["last-modified"])
        if since is not None and modified is not None and since >= modified:
            return True
    return False


def _parse_range(http_range: str, file_size: int) -> list[tuple[int, int]]:
    try:
        units, range_ = http_range.split("=", 1)
    except ValueError as error:
        raise _MalformedRange() from error
    if units.strip().lower() != "bytes":
        raise _MalformedRange("Only support bytes range")
    ranges = [
        (
            int(start) if start else file_size - int(end),
            int(end) + 1 if start and end and int(end) < file_size else file_size,
        )
        for start, end in RANGE_PATTERN.findall(range_)
        if (start, end) != ("", "")
    ]
    if not ranges:
        raise _MalformedRange("Range header: range must be requested")
    if any(not (0 <= start < file_size) for start, _ in ranges):
        raise _RangeNotSatisfiable(file_size)
    if any(start > end for start, end in ranges):
        raise _MalformedRange("Range header: start must be less than end")
    if len(ranges) == 1:
        return ranges
    merged: list[tuple[int, int]] = []
    for start, end in ranges:
        for index, (p_start, p_end) in enumerate(merged):
            if start > p_end:
                continue
            if end < p_start:
                merged.insert(index, (start, end))
                break
            merged[index] = (min(start, p_start), max(end, p_end))
            break
        else:
            merged.append((start, end))
    return merged


def _read(path: str, start: int = 0, end: int | None = None) -> bytes:
    with open(path, "rb") as handle:
        handle.seek(start)
        return handle.read() if end is None else handle.read(end - start)


def file_response(
    request: HttpRequest, path: str, stat_result: os.stat_result, status: int = 200
) -> HttpResponse:
    """Return ``path`` with Starlette's headers, conditional and range handling."""
    headers = _stat_headers(path, stat_result)
    if status == 200 and _is_not_modified(headers, request):
        response = HttpResponse(status=304)
        del response["Content-Type"]
        for name in NOT_MODIFIED_HEADERS:
            if name in headers:
                response[name] = headers[name]
        return response
    head = request.method == "HEAD"
    size = stat_result.st_size
    http_range = request.headers.get("Range")
    if_range = request.headers.get("If-Range")
    use_range = http_range is not None and (
        if_range is None or if_range in (headers["last-modified"], headers["etag"])
    )
    body: bytes
    if not use_range:
        body = b"" if head else _read(path)
    else:
        try:
            ranges = _parse_range(http_range, size)
        except _MalformedRange as error:
            return _plain_text(error.content, 400)
        except _RangeNotSatisfiable as error:
            return _plain_text("", 416, {"content-range": f"*/{error.max_size}"})
        status = 206
        if len(ranges) == 1:
            start, end = ranges[0]
            headers["content-range"] = f"bytes {start}-{end - 1}/{size}"
            headers["content-length"] = str(end - start)
            body = b"" if head else _read(path, start, end)
        else:
            boundary = token_hex(13)
            content_type = headers["content-type"]
            parts = []
            for start, end in ranges:
                parts.append(
                    f"--{boundary}\nContent-Type: {content_type}\n"
                    f"Content-Range: bytes {start}-{end - 1}/{size}\n\n".encode(
                        "latin-1"
                    )
                )
                parts.append(_read(path, start, end))
                parts.append(b"\n")
            parts.append(f"\n--{boundary}--\n".encode("latin-1"))
            full = b"".join(parts)
            headers["content-range"] = f"multipart/byteranges; boundary={boundary}"
            headers["content-length"] = str(len(full))
            body = b"" if head else full
    response = HttpResponse(body, status=status)
    del response["Content-Type"]
    for name, value in headers.items():
        response[name] = value
    return response


def _static_response(request: HttpRequest, dist: Path, path: str) -> HttpResponse:
    """Starlette ``StaticFiles(html=True).get_response`` for one path.

    Raises:
        HttpError: 405, 404 or 401 (rendered in the shared error shape).
    """
    if request.method not in ("GET", "HEAD"):
        raise HttpError(405)
    try:
        full_path, stat_result = _lookup(dist, path)
    except PermissionError as error:
        raise HttpError(401) from error
    except OSError as error:
        if error.errno == errno.ENAMETOOLONG:
            raise HttpError(404) from error
        raise
    if stat_result and stat.S_ISREG(stat_result.st_mode):
        return file_response(request, full_path, stat_result)
    if stat_result and stat.S_ISDIR(stat_result.st_mode):
        index_path, index_stat = _lookup(dist, os.path.join(path, "index.html"))
        if index_stat is not None and stat.S_ISREG(index_stat.st_mode):
            if not request.path.endswith("/"):
                return _directory_redirect(request)
            return file_response(request, index_path, index_stat)
    page_path, page_stat = _lookup(dist, "404.html")
    if page_stat and stat.S_ISREG(page_stat.st_mode):
        return file_response(request, page_path, page_stat, status=404)
    raise HttpError(404)


def _directory_redirect(request: HttpRequest) -> HttpResponse:
    host = request.META.get("HTTP_HOST") or (
        f"{request.META.get('SERVER_NAME')}:{request.META.get('SERVER_PORT')}"
    )
    url = f"{request.scheme}://{host}{request.path}/"
    query = request.META.get("QUERY_STRING", "")
    if query:
        url += f"?{query}"
    response = HttpResponse(status=307)
    del response["Content-Type"]
    response["Location"] = quote(url, safe=":/%#?=@[]!$&'()*+,;")
    return response


def spa_response(request: HttpRequest, dist: Path) -> HttpResponse:
    """Serve ``request.path`` from ``dist``, falling back to ``index.html``."""
    path = os.path.normpath(os.path.join(*request.path_info.split("/")))
    try:
        try:
            return _static_response(request, dist, path)
        except HttpError as error:
            if error.status_code != 404 or path == "api" or path.startswith("api/"):
                raise
            return _static_response(request, dist, "index.html")
    except HttpError as error:
        return response_for(error)

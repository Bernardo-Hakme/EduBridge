"""Deterministic request recording for backend parity checks.

The parity corpus was recorded from the original FastAPI backend before the
Django rewrite (``golden/*.json.gz``). Replaying the same scenario against the
current backend must give byte-identical status codes, headers, bodies and
database rows.

Determinism: UUIDs come from a counter, join codes from a seeded RNG and the
clock is set per request (``BASE_TIME`` + one second per request, with a
non-zero microsecond part so stored timestamps keep their fraction).
"""

from __future__ import annotations

import gzip
import json
import os
import random
import re
import secrets
import sqlite3
import uuid
from collections.abc import Callable, Iterator
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import httpx

BASE_TIME = datetime(2026, 1, 5, 9, 0, 0, 123456, tzinfo=UTC)
GOLDEN_DIR = Path(__file__).parent / "golden"
IGNORED_HEADERS = {"date", "server"}
TABLES = ("cohort", "student", "testsession", "answer", "skillstate")
STATIC_MTIME = 1_767_600_000  # fixed mtime for the stub frontend build
# Deleting a cookie writes ``expires=<now>`` from the wall clock; keep its
# format but not its value.
COOKIE_EXPIRES = re.compile(
    r"expires=(Mon|Tue|Wed|Thu|Fri|Sat|Sun), \d{2} [A-Z][a-z]{2} \d{4} "
    r"\d{2}:\d{2}:\d{2} GMT"
)


def _normalize_header(name: str, value: str) -> str:
    if name == "set-cookie":
        return COOKIE_EXPIRES.sub("expires=<http-date>", value)
    return value


# Settings that must not leak in from a developer's ../.env file.
PARITY_ENV = {
    "LLM_ENABLED": "false",
    "LLM_API_KEY": "",
    "CONTENT_DIR": "",
    "DEFAULT_LANG": "en",
    "ENGINE_MAX_QUESTIONS": "24",
    "ENGINE_RULES": "v2",
    "SESSION_COOKIE_HOURS": "24",
    "SESSION_COOKIE_SECURE": "false",
}


class Clock:
    """The time every ``utc_now()`` call returns during one request."""

    def __init__(self) -> None:
        self.now = BASE_TIME
        self.offset = timedelta()

    def at_step(self, step: int) -> None:
        self.now = BASE_TIME + self.offset + timedelta(seconds=step)


def install_determinism(clock: Clock) -> None:
    """Patch UUIDs, the clock and join-code randomness in ``app.models``."""
    import app.models as models

    counter = iter(range(1, 10**9))

    class FrozenDatetime(datetime):
        @classmethod
        def now(cls, tz=None):  # type: ignore[override]
            return clock.now if tz is not None else clock.now.replace(tzinfo=None)

    models.datetime = FrozenDatetime
    models.uuid4 = lambda: uuid.UUID(int=next(counter), version=4)
    rng = random.Random(20260105)
    secrets.choice = rng.choice  # join codes


def make_stub_dist(root: Path) -> Path:
    """Create a tiny fake ``frontend/dist`` with fixed contents and mtimes."""
    dist = root / "dist"
    (dist / "assets").mkdir(parents=True, exist_ok=True)
    files = {
        "index.html": "<!doctype html><html><body><div id=root></div>"
        '<script src="/assets/app.js"></script></body></html>\n',
        "assets/app.js": "console.log('EduBridge parity stub');\n" * 4,
        "assets/app.css": "body { margin: 0; }\n",
        "favicon.svg": "<svg xmlns='http://www.w3.org/2000/svg'/>\n",
    }
    for name, text in files.items():
        path = dist / name
        path.write_text(text, encoding="utf-8")
        os.utime(path, (STATIC_MTIME, STATIC_MTIME))
    return dist


@dataclass
class Recorder:
    """Send requests through ``client`` and keep a normalized transcript."""

    client: httpx.Client
    clock: Clock
    exchanges: list[dict[str, Any]] = field(default_factory=list)

    def __call__(
        self,
        label: str,
        method: str,
        url: str,
        *,
        json_body: Any = None,
        content: str | bytes | None = None,
        headers: dict[str, str] | None = None,
    ) -> httpx.Response:
        self.clock.at_step(len(self.exchanges))
        kwargs: dict[str, Any] = {"headers": headers or {}}
        if json_body is not None:
            kwargs["json"] = json_body
        if content is not None:
            kwargs["content"] = content
        response = self.client.request(method, url, follow_redirects=False, **kwargs)
        body = response.content
        try:
            text = body.decode("utf-8")
        except UnicodeDecodeError:
            text = body.decode("latin-1")
        self.exchanges.append(
            {
                "label": label,
                "request": {
                    "method": method,
                    "url": url,
                    "json": json_body,
                    "content": content if isinstance(content, str) else None,
                    "headers": headers or {},
                },
                "status": response.status_code,
                "headers": sorted(
                    [name.lower(), _normalize_header(name.lower(), value)]
                    for name, value in response.headers.multi_items()
                    if name.lower() not in IGNORED_HEADERS
                ),
                "body": text,
            }
        )
        return response


def dump_database(path: Path) -> dict[str, Any]:
    """Return the app tables' DDL, rows and ``user_version`` (no Django tables)."""
    connection = sqlite3.connect(path)
    try:
        schema = [
            row[0]
            for row in connection.execute(
                "SELECT sql FROM sqlite_master WHERE sql IS NOT NULL "
                f"AND tbl_name IN ({','.join('?' * len(TABLES))}) ORDER BY name",
                TABLES,
            )
        ]
        rows = {
            table: [
                list(row)
                for row in connection.execute(f"SELECT * FROM {table} ORDER BY rowid")
            ]
            for table in TABLES
        }
        version = connection.execute("PRAGMA user_version").fetchone()[0]
    finally:
        connection.close()
    return {"schema": schema, "rows": rows, "user_version": version}


def save_transcript(path: Path, transcript: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    data = json.dumps(transcript, ensure_ascii=False, indent=1).encode("utf-8")
    with gzip.GzipFile(path, "wb", mtime=0) as handle:
        handle.write(data)


def load_transcript(path: Path) -> dict[str, Any]:
    with gzip.open(path, "rb") as handle:
        return json.loads(handle.read().decode("utf-8"))


def differences(expected: dict[str, Any], actual: dict[str, Any]) -> Iterator[str]:
    """Yield a readable line for every difference between two transcripts."""
    left, right = expected["exchanges"], actual["exchanges"]
    if len(left) != len(right):
        yield f"exchange count {len(left)} != {len(right)}"
    for old, new in zip(left, right, strict=False):
        where = f"[{old['label']}] {old['request']['method']} {old['request']['url']}"
        if old["label"] != new["label"]:
            yield f"{where}: scenario diverged (now {new['label']})"
            return
        for key in ("status", "headers", "body"):
            if old[key] != new[key]:
                yield (
                    f"{where}: {key} differs\n"
                    f"  expected: {str(old[key])[:600]}\n"
                    f"  actual:   {str(new[key])[:600]}"
                )

    def ddl(statements: list[str]) -> list[str]:
        return [" ".join(sql.split()) for sql in statements]

    if ddl(expected["database"]["schema"]) != ddl(actual["database"]["schema"]):
        yield (
            "database schema differs:\n"
            f"  expected: {expected['database']['schema']}\n"
            f"  actual:   {actual['database']['schema']}"
        )
    old_version = expected["database"]["user_version"]
    new_version = actual["database"]["user_version"]
    if old_version != new_version:
        yield f"database user_version {old_version} != {new_version}"
    for table in TABLES:
        old_rows = expected["database"]["rows"][table]
        new_rows = actual["database"]["rows"][table]
        if old_rows != new_rows:
            first = next(
                (
                    i
                    for i, pair in enumerate(zip(old_rows, new_rows, strict=False))
                    if pair[0] != pair[1]
                ),
                min(len(old_rows), len(new_rows)),
            )
            yield (
                f"table {table}: {len(old_rows)} vs {len(new_rows)} rows; first "
                f"difference at row {first}:\n"
                f"  expected: {old_rows[first] if first < len(old_rows) else None}\n"
                f"  actual:   {new_rows[first] if first < len(new_rows) else None}"
            )


SeedFn = Callable[[], None]

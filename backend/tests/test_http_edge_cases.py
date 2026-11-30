"""HTTP behavior the parity corpus does not exercise (FastAPI semantics kept).

The recorded corpus (``tests/parity``) pins the normal and error responses.
These tests cover what it cannot record deterministically: server errors,
undecodable bodies, ignored ``Accept`` headers, ``HEAD`` handling, multipart
ranges, host checks and the absence of Django's own headers and pages.
"""

import os
from pathlib import Path

import pytest
from django.test import override_settings
from httpx import Client

from app.api.views import health

DJANGO_HEADERS = {
    "x-frame-options",
    "x-content-type-options",
    "referrer-policy",
    "cross-origin-opener-policy",
    "vary",
    "allow",
}


def test_unexpected_errors_use_the_error_shape(client: Client, monkeypatch, caplog):
    def broken() -> None:
        raise RuntimeError("boom")

    monkeypatch.setattr(health, "get_content", broken)
    reply = client.get("/api/health")
    assert reply.status_code == 500
    assert reply.json() == {
        "error": {"code": "internal_error", "message": "Internal server error"}
    }
    assert "boom" in caplog.text  # logged with the traceback, never sent


def test_undecodable_json_body_is_a_400(client: Client) -> None:
    reply = client.post(
        "/api/cohorts",
        content=b'{"name": "\xff\xfe"}',
        headers={"Content-Type": "application/json"},
    )
    assert reply.status_code == 400
    assert reply.json() == {
        "error": {"code": "http_400", "message": "There was an error parsing the body"}
    }


def test_body_errors_come_before_language_errors(client: Client) -> None:
    reply = client.post(
        "/api/sessions?lang=xx",
        content="{",
        headers={"Content-Type": "application/json"},
    )
    assert reply.status_code == 422  # invalid JSON is reported first
    reply = client.post("/api/sessions?lang=xx&view=bad", json={})
    assert reply.status_code == 400  # then the language, then field errors
    assert reply.json()["error"]["code"] == "unsupported_language"


def test_query_and_body_errors_are_reported_together(client: Client) -> None:
    reply = client.post("/api/sessions?view=bad", json={})
    assert reply.json()["error"]["message"] == (
        "query.view: Input should be 'student' or 'tutor'; "
        "body.student_id: Field required"
    )


@pytest.mark.parametrize(
    "accept", ["text/html", "application/xml", "text/plain;q=1, */*;q=0"]
)
def test_accept_header_is_ignored(client: Client, accept: str) -> None:
    reply = client.get("/api/health", headers={"Accept": accept})
    assert reply.status_code == 200
    assert reply.headers["content-type"] == "application/json"


def test_format_query_parameter_is_ignored(client: Client) -> None:
    reply = client.get("/api/health?format=api")
    assert reply.status_code == 200
    assert reply.headers["content-type"] == "application/json"


def test_no_django_or_drf_headers(client: Client) -> None:
    for reply in (
        client.get("/api/health"),
        client.post("/api/cohorts", json={}),
        client.get("/api/missing"),
        client.put("/api/health"),
    ):
        assert DJANGO_HEADERS.isdisjoint(reply.headers.keys())
        assert reply.headers["content-type"] == "application/json"
        assert reply.headers["content-length"] == str(len(reply.content))


def test_no_csrf_check_on_unsafe_methods(client: Client) -> None:
    reply = client.post(
        "/api/cohorts",
        json={"name": "No CSRF"},
        headers={"Origin": "https://elsewhere.example", "Cookie": "csrftoken=x"},
    )
    assert reply.status_code == 201


def test_head_keeps_headers_without_body(client: Client) -> None:
    reply = client.head("/openapi.json")
    assert reply.status_code == 200
    assert reply.content == b""
    assert int(reply.headers["content-length"]) > 1000


def test_unknown_paths_never_render_html(client: Client) -> None:
    for path in ("/static/x.js", "/admin/", "/api/../etc/passwd", "/%00"):
        reply = client.get(path)
        assert reply.headers["content-type"] == "application/json", path


def test_restricted_hosts_are_rejected_in_the_error_shape(client: Client) -> None:
    with override_settings(ALLOWED_HOSTS=["edubridge.example"]):
        bad = client.get("/api/health", headers={"Host": "evil.example"})
        good = client.get("/api/health", headers={"Host": "edubridge.example"})
    assert bad.status_code == 400
    assert bad.json() == {"error": {"code": "http_400", "message": "Bad Request"}}
    assert good.status_code == 200


def test_multipart_ranges_from_the_built_frontend(tmp_path: Path) -> None:
    dist = tmp_path / "dist"
    (dist / "assets").mkdir(parents=True)
    (dist / "index.html").write_text("<!doctype html>")
    (dist / "assets" / "a.txt").write_text("0123456789" * 10)
    from tests.conftest import make_client

    with override_settings(FRONTEND_DIST=dist), make_client() as client:
        reply = client.get("/assets/a.txt", headers={"Range": "bytes=0-1, 50-51"})
    assert reply.status_code == 206
    boundary = reply.headers["content-range"].split("boundary=")[1]
    assert reply.headers["content-range"].startswith("multipart/byteranges")
    assert int(reply.headers["content-length"]) == len(reply.content)
    text = reply.text
    assert "Content-Range: bytes 0-1/100\n\n01\n" in text
    assert "Content-Range: bytes 50-51/100\n\n01\n" in text
    assert text.endswith(f"\n--{boundary}--\n")


def test_built_frontend_paths_cannot_escape(tmp_path: Path) -> None:
    dist = tmp_path / "dist"
    dist.mkdir()
    (dist / "index.html").write_text("index")
    (tmp_path / "secret.txt").write_text("secret")
    os.symlink(tmp_path / "secret.txt", dist / "link.txt")
    from tests.conftest import make_client

    with override_settings(FRONTEND_DIST=dist), make_client() as client:
        assert client.get("/link.txt").text == "index"
        assert client.get("/..%2Fsecret.txt").text == "index"

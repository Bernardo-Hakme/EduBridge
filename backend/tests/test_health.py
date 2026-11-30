"""Smoke tests for API health and app startup."""

from httpx import Client

from app.content.loader import get_content
from app.engine import ENGINE_VERSION


def test_health_returns_ok(client: Client) -> None:
    """The health endpoint must be reachable and report versions and counts."""
    response = client.get("/api/health")

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["content_version"] == get_content().version
    assert body["engine_version"] == ENGINE_VERSION
    assert body["active_skills"] == 23
    assert body["active_items"] == len(get_content().active_items())
    assert body["languages"][:2] == ["en", "de"]

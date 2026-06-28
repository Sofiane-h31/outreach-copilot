"""Smoke tests for the API surface.

We assert the app builds and exposes the documented endpoints, and that /health
responds. The endpoints that call LLMs/Qdrant are covered by their own unit tests
with injected dependencies.
"""

from agent.api import app, health


def test_health_ok():
    assert health() == {"status": "ok"}


def test_documented_endpoints_are_registered():
    paths = {route.path for route in app.routes if hasattr(route, "path")}
    for endpoint in ("/health", "/enrich", "/score", "/outreach", "/followup", "/ingest"):
        assert endpoint in paths

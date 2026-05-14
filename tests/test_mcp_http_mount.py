"""Smoke tests for Streamable HTTP MCP mounted on the FastAPI app."""

from collections.abc import Generator

import pytest
from fastapi.testclient import TestClient

from mortgage_platform.main import app


@pytest.fixture(scope="module")
def app_client() -> Generator[TestClient, None, None]:
    """Single TestClient: StreamableHTTPSessionManager.run() must run at most once per process."""
    with TestClient(app) as client:
        yield client


def test_root_includes_mcp_url_when_mount_enabled(app_client: TestClient) -> None:
    r = app_client.get("/")
    assert r.status_code == 200
    data = r.json()
    assert "mcp_streamable_http" in data
    assert str(data["mcp_streamable_http"]).endswith("/mcp")


def test_mcp_mount_accepts_post(app_client: TestClient) -> None:
    """Empty JSON is not a valid MCP message; we only assert the route is mounted (not 404)."""
    r = app_client.post("/mcp", json={})
    assert r.status_code != 404

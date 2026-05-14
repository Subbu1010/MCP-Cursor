"""Streamable HTTP MCP ASGI app for mounting on FastAPI (URL-based MCP clients)."""

from __future__ import annotations

from starlette.types import ASGIApp

from mortgage_platform.mcp.server import mcp

_mcp_http_app: ASGIApp | None = None


def get_mcp_http_mount_app() -> ASGIApp:
    """Return ASGI app mounted at `MCP_HTTP_MOUNT_PATH`; inner route is `/` (full URL …/mcp)."""
    global _mcp_http_app
    if _mcp_http_app is None:
        mcp.settings.streamable_http_path = "/"
        _mcp_http_app = mcp.streamable_http_app()
    return _mcp_http_app

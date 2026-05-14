"""Run MCP over Streamable HTTP (URL) on `MCP_HTTP_HOST`:`MCP_HTTP_PORT` (default /mcp)."""

from mortgage_platform.core.config import get_settings
from mortgage_platform.mcp.server import mcp


def main() -> None:
    settings = get_settings()
    mcp.settings.host = settings.mcp_http_host
    mcp.settings.port = settings.mcp_http_port
    mcp.run(transport="streamable-http")


if __name__ == "__main__":
    main()

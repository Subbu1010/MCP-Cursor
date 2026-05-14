from collections.abc import AsyncIterator
from contextlib import AsyncExitStack, asynccontextmanager
from typing import Any

from fastapi import APIRouter, FastAPI, Request
from fastapi.responses import JSONResponse
from starlette.middleware.cors import CORSMiddleware

from mortgage_platform import __version__
from mortgage_platform.api.v1 import (
    admin,
    customers,
    health,
    loans,
    mcp_bridge,
    mortgage,
    rag,
    underwriting,
)
from mortgage_platform.core.config import get_settings
from mortgage_platform.core.logging import configure_logging
from mortgage_platform.core.telemetry import instrument_fastapi, setup_telemetry
from mortgage_platform.domain.errors import DomainError
from mortgage_platform.mcp.http_app import get_mcp_http_mount_app
from mortgage_platform.mcp.server import mcp as mortgage_mcp


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    settings = get_settings()
    async with AsyncExitStack() as stack:
        if settings.mount_mcp_http_on_api:
            get_mcp_http_mount_app()
            await stack.enter_async_context(mortgage_mcp.session_manager.run())
        configure_logging(json_logs=settings.environment != "development")
        setup_telemetry()
        yield


app = FastAPI(
    title="Mortgage MCP Enterprise API",
    version=__version__,
    lifespan=lifespan,
)

instrument_fastapi(app)

_settings = get_settings()
if _settings.mount_mcp_http_on_api:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=False,
        allow_methods=["*"],
        allow_headers=["*"],
        expose_headers=["mcp-session-id"],
    )


@app.exception_handler(DomainError)
async def domain_error_handler(_: Request, exc: DomainError) -> JSONResponse:
    body = {
        "title": "Domain Error",
        "code": exc.code,
        "detail": exc.message,
        "meta": exc.details,
    }
    return JSONResponse(status_code=422, content=body)


v1 = APIRouter(prefix="/api/v1")
v1.include_router(mortgage.router)
v1.include_router(customers.router)
v1.include_router(loans.router)
v1.include_router(underwriting.router)
v1.include_router(rag.router)
v1.include_router(mcp_bridge.router)
v1.include_router(admin.router)

app.include_router(v1)
app.include_router(health.router)

if _settings.mount_mcp_http_on_api:
    _mp = _settings.mcp_http_mount_path.strip() or "/mcp"
    if not _mp.startswith("/"):
        _mp = "/" + _mp
    app.mount(_mp, get_mcp_http_mount_app())


@app.get("/")
async def root(request: Request) -> dict[str, Any]:
    body: dict[str, Any] = {
        "service": "mortgage-mcp-enterprise",
        "version": __version__,
        "docs": "/docs",
    }
    if _settings.mount_mcp_http_on_api:
        mp = _settings.mcp_http_mount_path.strip() or "/mcp"
        if not mp.startswith("/"):
            mp = "/" + mp
        base = str(request.base_url).rstrip("/")
        body["mcp_streamable_http"] = f"{base}{mp}"
    return body

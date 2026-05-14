import uvicorn

from mortgage_platform.core.config import get_settings


def run_api() -> None:
    settings = get_settings()
    uvicorn.run(
        "mortgage_platform.main:app",
        host=settings.api_host,
        port=settings.api_port,
        factory=False,
        reload=settings.environment == "development",
    )

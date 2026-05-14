from pathlib import Path
from typing import Any

from fastapi import APIRouter
from fastapi.responses import Response
from prometheus_client import CONTENT_TYPE_LATEST, generate_latest

from mortgage_platform.core.config import get_settings

router = APIRouter(tags=["Health"])


@router.get("/health/live")
async def live() -> dict[str, str]:
    return {"status": "live"}


@router.get("/health/ready")
async def ready() -> dict[str, Any]:
    settings = get_settings()
    meta_ok = settings.metadata_dir.exists()
    faiss_dir = Path(settings.faiss_index_dir)
    faiss_ok = (faiss_dir / "index.faiss").exists() and (faiss_dir / "chunks.json").exists()
    checks = {"metadata_dir": meta_ok, "faiss_index": faiss_ok}
    status = "ready" if meta_ok else "not_ready"
    return {"status": status, "checks": checks}


@router.get("/metrics")
async def metrics() -> Response:
    return Response(content=generate_latest(), media_type=CONTENT_TYPE_LATEST)

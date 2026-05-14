from fastapi import APIRouter

from mortgage_platform.api.deps import SettingsDep

router = APIRouter(prefix="/admin", tags=["Admin"])


@router.get("/metadata")
async def list_metadata(settings: SettingsDep) -> dict:
    root = settings.metadata_dir
    if not root.exists():
        return {"files": [], "warning": "metadata_dir not found"}
    files = sorted(str(p.name) for p in root.glob("*.json"))
    return {"files": files, "metadata_dir": str(root.resolve())}

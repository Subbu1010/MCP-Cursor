import json
from pathlib import Path
from typing import Any

from mortgage_platform.core.config import Settings, get_settings


def load_json(path: Path) -> dict[str, Any]:
    with path.open(encoding="utf-8") as f:
        return json.load(f)


class MetadataService:
    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()
        self._root = self.settings.metadata_dir

    def _path(self, name: str) -> Path:
        return self._root / name

    def mortgage_calculator(self) -> tuple[dict[str, Any], str]:
        data = load_json(self._path("mortgage_calculator_metadata.json"))
        v = data["active_version"]
        return data["versions"][v], v

    def interest_rates(self) -> tuple[dict[str, Any], str]:
        data = load_json(self._path("interest_rate_metadata.json"))
        v = data["active_version"]
        return data["versions"][v], v

    def underwriting(self) -> tuple[dict[str, Any], str]:
        data = load_json(self._path("underwriting_metadata.json"))
        v = data["active_version"]
        return data["versions"][v], v

    def customers(self) -> tuple[dict[str, Any], str]:
        data = load_json(self._path("customer_profile_metadata.json"))
        v = data["active_version"]
        return data["versions"][v], v

    def versions_bundle(self, keys: dict[str, str]) -> dict[str, str]:
        return {k: v for k, v in keys.items() if v}

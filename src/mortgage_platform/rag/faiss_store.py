import json
from pathlib import Path
from typing import Any

import faiss
import numpy as np

from mortgage_platform.core.config import Settings, get_settings


def _l2_normalize(vecs: np.ndarray) -> np.ndarray:
    norms = np.linalg.norm(vecs, axis=1, keepdims=True)
    norms = np.where(norms == 0, 1, norms)
    return vecs / norms


class FaissStore:
    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()
        self.index_dir = Path(self.settings.faiss_index_dir)
        self._index: faiss.Index | None = None
        self._chunks: list[dict[str, Any]] = []
        self._dim: int = self.settings.embedding_dimension

    @property
    def loaded(self) -> bool:
        return self._index is not None and self._index.ntotal > 0

    def load(self) -> None:
        index_path = self.index_dir / "index.faiss"
        chunks_path = self.index_dir / "chunks.json"
        manifest_path = self.index_dir / "manifest.json"
        if not index_path.exists() or not chunks_path.exists():
            self._index = None
            self._chunks = []
            return
        with manifest_path.open(encoding="utf-8") as f:
            manifest = json.load(f)
        self._dim = int(manifest.get("dim", self._dim))
        self._index = faiss.read_index(str(index_path))
        with chunks_path.open(encoding="utf-8") as f:
            self._chunks = json.load(f)

    def search(self, query_embedding: np.ndarray, top_k: int) -> list[tuple[int, float]]:
        if self._index is None or self._index.ntotal == 0:
            return []
        q = query_embedding.astype(np.float32).reshape(1, -1)
        q = _l2_normalize(q)
        scores, idxs = self._index.search(q, min(top_k, self._index.ntotal))
        out: list[tuple[int, float]] = []
        for score, i in zip(scores[0], idxs[0], strict=False):
            if i < 0:
                continue
            out.append((int(i), float(score)))
        return out

    def chunk(self, idx: int) -> dict[str, Any] | None:
        if 0 <= idx < len(self._chunks):
            return self._chunks[idx]
        return None

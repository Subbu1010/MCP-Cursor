from typing import Any

from mortgage_platform.core.config import get_settings
from mortgage_platform.domain.models.rag import (
    RagChunk,
    RagQARequest,
    RagQAResponse,
    RagSearchResponse,
)
from mortgage_platform.rag.faiss_store import FaissStore
from mortgage_platform.rag.gemini_client import GeminiClient


class RagService:
    def __init__(
        self,
        store: FaissStore | None = None,
        gemini: GeminiClient | None = None,
    ) -> None:
        self.settings = get_settings()
        self.store = store or FaissStore(self.settings)
        self.gemini = gemini or GeminiClient()
        self._loaded = False

    def _ensure_loaded(self) -> None:
        if not self._loaded:
            self.store.load()
            self._loaded = True

    def _passes_filters(
        self,
        meta: dict[str, Any],
        jurisdiction: str | None,
        product_type: str | None,
    ) -> bool:
        if jurisdiction and meta.get("jurisdiction") and meta.get("jurisdiction") != jurisdiction:
            return False
        if product_type and meta.get("product_type") and meta.get("product_type") != product_type:
            return False
        return True

    async def search(
        self,
        query: str,
        top_k: int | None = None,
        jurisdiction: str | None = None,
        product_type: str | None = None,
    ) -> RagSearchResponse:
        self._ensure_loaded()
        k = top_k or self.settings.rag_top_k_default
        if not self.store.loaded:
            return RagSearchResponse(chunks=[])
        try:
            qv = await self.gemini.embed_query(query)
        except RuntimeError:
            return RagSearchResponse(chunks=[])

        raw = self.store.search(qv, k * 4)
        chunks: list[RagChunk] = []
        for idx, score in raw:
            if score < self.settings.rag_min_score:
                continue
            row = self.store.chunk(idx)
            if not row:
                continue
            meta = row.get("metadata") or {}
            if not self._passes_filters(meta, jurisdiction, product_type):
                continue
            chunks.append(
                RagChunk(
                    citation_id=row.get("citation_id", f"chunk-{idx}"),
                    snippet=row.get("text", "")[:4000],
                    score=score,
                    metadata=meta,
                )
            )
            if len(chunks) >= k:
                break
        return RagSearchResponse(chunks=chunks)

    async def qa(self, req: RagQARequest) -> RagQAResponse:
        retrieved = await self.search(
            req.question,
            top_k=self.settings.rag_top_k_default,
            jurisdiction=req.jurisdiction,
        )
        if not retrieved.chunks:
            ans = (
                "No relevant policy passages were retrieved. "
                "Ingest documents or configure GEMINI_API_KEY."
            )
            return RagQAResponse(
                answer=ans,
                citations=[],
                confidence=0.0,
            )
        context = "\n\n".join(
            f"[{c.citation_id}] {c.snippet}" for c in retrieved.chunks
        )
        answer = await self.gemini.generate_qa(req.question, context)
        citations = [
            {"citation_id": c.citation_id, "metadata": c.metadata, "score": c.score}
            for c in retrieved.chunks
        ]
        conf = sum(c.score for c in retrieved.chunks) / max(1, len(retrieved.chunks))
        return RagQAResponse(answer=answer, citations=citations, confidence=float(conf))

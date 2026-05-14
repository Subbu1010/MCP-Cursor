import asyncio
from typing import Any

import numpy as np

from mortgage_platform.core.config import get_settings


class GeminiClient:
    def __init__(self) -> None:
        self.settings = get_settings()
        self._configured = False

    def _ensure(self) -> bool:
        if not self.settings.gemini_api_key:
            return False
        if not self._configured:
            import google.generativeai as genai

            genai.configure(api_key=self.settings.gemini_api_key)
            self._configured = True
        return True

    def embed_texts_sync(self, texts: list[str]) -> np.ndarray:
        if not self._ensure():
            raise RuntimeError("GEMINI_API_KEY not configured")
        import google.generativeai as genai

        vectors: list[list[float]] = []
        for t in texts:
            r = genai.embed_content(model=self.settings.gemini_model_embed, content=t)
            emb = r.get("embedding")
            if emb is None and hasattr(r, "embedding"):
                emb = r.embedding  # type: ignore[union-attr]
            if emb is None:
                raise RuntimeError("Unexpected embed response shape")
            vectors.append(list(emb))
        return np.array(vectors, dtype=np.float32)

    def embed_query_sync(self, text: str) -> np.ndarray:
        return self.embed_texts_sync([text])[0]

    async def embed_query(self, text: str) -> np.ndarray:
        return await asyncio.to_thread(self.embed_query_sync, text)

    async def generate_qa(self, question: str, context: str) -> str:
        if not self._ensure():
            return (
                "Generative answers are disabled without GEMINI_API_KEY. "
                "Use mortgage_policy_search for retrieval-only results."
            )
        import google.generativeai as genai

        model = genai.GenerativeModel(self.settings.gemini_model_generate)
        prompt = (
            "You are a mortgage policy assistant. Answer using ONLY the context. "
            "If the context is insufficient, say you cannot find it in the provided sources. "
            "End with a short 'Sources:' line listing document titles from metadata if present.\n\n"
            f"Context:\n{context}\n\nQuestion: {question}"
        )

        def _run() -> str:
            resp = model.generate_content(prompt)
            return getattr(resp, "text", None) or str(resp)

        return await asyncio.to_thread(_run)

    async def generate_underwriting_narrative(
        self,
        application_summary: dict[str, Any],
        risk: dict[str, Any],
        rag_context: str,
    ) -> str:
        if not self._ensure():
            return (
                "Underwriting narrative generation requires GEMINI_API_KEY. "
                f"Structured risk summary: {risk}"
            )
        import google.generativeai as genai

        model = genai.GenerativeModel(self.settings.gemini_model_generate)
        prompt = (
            "Summarize underwriting posture for internal reviewers. "
            "Be concise, cite policy context only as supporting narrative, "
            "and do not contradict the structured risk JSON.\n\n"
            f"Application:\n{application_summary}\n\n"
            f"Risk engine:\n{risk}\n\nPolicy excerpts:\n{rag_context}"
        )

        def _run() -> str:
            resp = model.generate_content(prompt)
            return getattr(resp, "text", None) or str(resp)

        return await asyncio.to_thread(_run)

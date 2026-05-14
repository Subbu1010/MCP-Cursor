from fastapi import APIRouter

from mortgage_platform.domain.models.rag import (
    RagQARequest,
    RagQAResponse,
    RagSearchRequest,
    RagSearchResponse,
)
from mortgage_platform.rag.rag_service import RagService

router = APIRouter(prefix="/rag", tags=["RAG"])
_rag = RagService()


@router.post("/search", response_model=RagSearchResponse)
async def rag_search(body: RagSearchRequest) -> RagSearchResponse:
    return await _rag.search(
        body.query,
        top_k=body.top_k,
        jurisdiction=body.jurisdiction,
        product_type=body.product_type,
    )


@router.post("/qa", response_model=RagQAResponse)
async def rag_qa(body: RagQARequest) -> RagQAResponse:
    return await _rag.qa(body)

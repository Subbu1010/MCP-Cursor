from pydantic import BaseModel, Field


class RagSearchRequest(BaseModel):
    query: str = Field(..., min_length=1, max_length=2000)
    top_k: int = Field(default=8, ge=1, le=50)
    jurisdiction: str | None = None
    product_type: str | None = None


class RagChunk(BaseModel):
    citation_id: str
    snippet: str
    score: float
    metadata: dict = Field(default_factory=dict)


class RagSearchResponse(BaseModel):
    chunks: list[RagChunk]


class RagQARequest(BaseModel):
    question: str = Field(..., min_length=1, max_length=2000)
    session_id: str | None = None
    jurisdiction: str | None = None


class RagQAResponse(BaseModel):
    answer: str
    citations: list[dict] = Field(default_factory=list)
    confidence: float = 0.0

from mortgage_platform.domain.models.mortgage import (
    RiskAssessmentRequest,
    UnderwritingSummaryRequest,
    UnderwritingSummaryResponse,
)
from mortgage_platform.domain.services.risk import RiskService
from mortgage_platform.infra.metadata_service import MetadataService
from mortgage_platform.rag.gemini_client import GeminiClient
from mortgage_platform.rag.rag_service import RagService


class UnderwritingService:
    def __init__(
        self,
        metadata: MetadataService | None = None,
        risk: RiskService | None = None,
        rag: RagService | None = None,
        gemini: GeminiClient | None = None,
    ) -> None:
        self.metadata = metadata or MetadataService()
        self.risk = risk or RiskService(self.metadata)
        self.gemini = gemini or GeminiClient()
        self.rag = rag or RagService()

    async def summary(self, req: UnderwritingSummaryRequest) -> UnderwritingSummaryResponse:
        risk = self.risk.assess(RiskAssessmentRequest(application=req.application))
        flags = [f.code for f in risk.factors] + [f"RISK_TIER:{risk.risk_tier}"]

        search = await self.rag.search(
            query="Underwriting standards for DTI LTV and documentation requirements",
            top_k=4,
        )
        citations = [
            {"citation_id": c.citation_id, "metadata": c.metadata, "score": c.score}
            for c in search.chunks[:4]
        ]
        context = "\n".join(c.snippet for c in search.chunks)

        narrative = await self.gemini.generate_underwriting_narrative(
            application_summary=req.application.model_dump(),
            risk=risk.model_dump(),
            rag_context=context,
        )
        _, uv = self.metadata.underwriting()
        return UnderwritingSummaryResponse(
            structured_flags=flags,
            narrative=narrative,
            citations=citations,
            metadata_versions={"underwriting": uv},
        )

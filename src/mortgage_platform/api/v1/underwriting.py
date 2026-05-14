from fastapi import APIRouter, HTTPException

from mortgage_platform.domain.models.mortgage import (
    RiskAssessmentRequest,
    RiskAssessmentResponse,
    UnderwritingSummaryRequest,
    UnderwritingSummaryResponse,
)
from mortgage_platform.domain.services.risk import RiskService
from mortgage_platform.domain.services.underwriting import UnderwritingService

router = APIRouter(prefix="/underwriting", tags=["Underwriting"])
_risk = RiskService()
_uw = UnderwritingService()


@router.post("/risk", response_model=RiskAssessmentResponse)
async def risk(body: RiskAssessmentRequest) -> RiskAssessmentResponse:
    return _risk.assess(body)


@router.post("/summary", response_model=UnderwritingSummaryResponse)
async def summary(body: UnderwritingSummaryRequest) -> UnderwritingSummaryResponse:
    try:
        return await _uw.summary(body)
    except Exception as e:
        raise HTTPException(status_code=503, detail=str(e)) from e

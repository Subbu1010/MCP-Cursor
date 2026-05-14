from fastapi import APIRouter, HTTPException

from mortgage_platform.domain.errors import DomainError
from mortgage_platform.domain.models.mortgage import (
    DTIRequest,
    DTIResponse,
    EligibilityRequest,
    EligibilityResponse,
    LTVRequest,
    LTVResponse,
)
from mortgage_platform.domain.services.eligibility import EligibilityService
from mortgage_platform.domain.services.validation import ValidationService

router = APIRouter(prefix="/loans", tags=["Loan Evaluation"])
_val = ValidationService()
_elig = EligibilityService()


@router.post("/validate-dti", response_model=DTIResponse)
async def validate_dti(body: DTIRequest) -> DTIResponse:
    try:
        return _val.validate_dti(body)
    except DomainError as e:
        raise HTTPException(status_code=422, detail=e.message) from e


@router.post("/validate-ltv", response_model=LTVResponse)
async def validate_ltv(body: LTVRequest) -> LTVResponse:
    try:
        return _val.validate_ltv(body)
    except DomainError as e:
        raise HTTPException(status_code=422, detail=e.message) from e


@router.post("/eligibility", response_model=EligibilityResponse)
async def eligibility(body: EligibilityRequest) -> EligibilityResponse:
    try:
        return _elig.check(body)
    except DomainError as e:
        raise HTTPException(status_code=422, detail=e.message) from e

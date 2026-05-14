from fastapi import APIRouter, HTTPException

from mortgage_platform.domain.errors import DomainError
from mortgage_platform.domain.models.mortgage import (
    AmortizationRequest,
    AmortizationResponse,
    EMIRequest,
    EMIResponse,
    EscrowRequest,
    EscrowResponse,
    MortgageCalculateRequest,
    MortgageCalculateResponse,
    RefinanceRequest,
    RefinanceResponse,
)
from mortgage_platform.domain.services.calculator import MortgageCalculator
from mortgage_platform.domain.services.escrow import EscrowService
from mortgage_platform.domain.services.rates import InterestRateResponse, RateService
from mortgage_platform.domain.services.refinance import RefinanceService

router = APIRouter(prefix="/mortgage", tags=["Mortgage Calculations"])
_calc = MortgageCalculator()
_refi = RefinanceService()
_escrow = EscrowService()
_rates = RateService()


@router.get("/rates", response_model=InterestRateResponse)
async def rates(region_code: str | None = None) -> InterestRateResponse:
    return _rates.get_rates(region_code=region_code)


@router.post("/calculate", response_model=MortgageCalculateResponse)
async def calculate(body: MortgageCalculateRequest) -> MortgageCalculateResponse:
    try:
        return _calc.calculate(body)
    except DomainError as e:
        raise HTTPException(status_code=422, detail=e.message) from e


@router.post("/emi", response_model=EMIResponse)
async def emi(body: EMIRequest) -> EMIResponse:
    try:
        return _calc.emi(body)
    except DomainError as e:
        raise HTTPException(status_code=422, detail=e.message) from e


@router.post("/amortization", response_model=AmortizationResponse)
async def amortization(body: AmortizationRequest) -> AmortizationResponse:
    try:
        return _calc.amortization(body)
    except DomainError as e:
        raise HTTPException(status_code=422, detail=e.message) from e


@router.post("/refinance", response_model=RefinanceResponse)
async def refinance(body: RefinanceRequest) -> RefinanceResponse:
    try:
        return _refi.analyze(body)
    except DomainError as e:
        raise HTTPException(status_code=422, detail=e.message) from e


@router.post("/escrow", response_model=EscrowResponse)
async def escrow(body: EscrowRequest) -> EscrowResponse:
    return _escrow.estimate(body)

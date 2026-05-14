from decimal import Decimal

from mortgage_platform.domain.errors import DomainError
from mortgage_platform.domain.models.mortgage import (
    DTIRequest,
    EligibilityRequest,
    EligibilityResponse,
    LTVRequest,
)
from mortgage_platform.domain.services.calculator import monthly_payment
from mortgage_platform.domain.services.validation import ValidationService
from mortgage_platform.infra.metadata_service import MetadataService


def _d(s: str) -> Decimal:
    return Decimal(s)


class EligibilityService:
    def __init__(self, metadata: MetadataService | None = None) -> None:
        self.metadata = metadata or MetadataService()
        self.validation = ValidationService(self.metadata)

    def check(self, req: EligibilityRequest) -> EligibilityResponse:
        income_a = _d(req.annual_income)
        if income_a <= 0:
            raise DomainError("VALIDATION_ERROR", "annual_income must be positive")
        monthly_income = income_a / Decimal("12")
        rates, rv = self.metadata.interest_rates()
        products = rates.get("products") or []
        if not products:
            raise DomainError("NOT_FOUND", "no rate products configured")
        apr = Decimal(str(products[0]["base_rate_apr"]))
        term = 360
        loan = _d(req.loan_amount)
        housing = monthly_payment(loan, apr, term)

        dti = self.validation.validate_dti(
            DTIRequest(
                gross_monthly_income=str(monthly_income),
                proposed_housing_payment=str(housing),
                monthly_debts=req.monthly_debts,
            )
        )
        ltv = self.validation.validate_ltv(
            LTVRequest(
                loan_amount=req.loan_amount,
                appraised_value=req.property_value,
                purpose=req.purpose,
            )
        )

        reasons: list[str] = []
        if not dti.pass_total:
            reasons.append("DTI exceeds program limits")
        if not ltv.passed:
            reasons.append("LTV exceeds program limits for purpose")
        if req.fico_score < 620:
            reasons.append("FICO below typical conforming floor (metadata-driven review required)")

        eligible = len(reasons) == 0
        rec: list[str] = [p["product_code"] for p in products[:2]] if eligible else []

        _, uv = self.metadata.underwriting()
        return EligibilityResponse(
            eligible=eligible,
            reasons=reasons,
            recommended_products=rec,
            metadata_versions={
                "underwriting": uv,
                "interest_rate_sheet": rv,
            },
        )

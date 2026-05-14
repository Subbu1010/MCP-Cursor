from decimal import Decimal

from mortgage_platform.domain.models.mortgage import (
    DTIRequest,
    LTVRequest,
    RiskAssessmentRequest,
    RiskAssessmentResponse,
    RiskFactor,
)
from mortgage_platform.domain.services.validation import ValidationService
from mortgage_platform.infra.metadata_service import MetadataService


class RiskService:
    def __init__(self, metadata: MetadataService | None = None) -> None:
        self.metadata = metadata or MetadataService()
        self.validation = ValidationService(self.metadata)

    def assess(self, req: RiskAssessmentRequest) -> RiskAssessmentResponse:
        app = req.application
        inc_m = Decimal(app.annual_income) / Decimal("12")
        dti = self.validation.validate_dti(
            DTIRequest(
                gross_monthly_income=str(inc_m),
                proposed_housing_payment=app.proposed_housing_payment,
                monthly_debts=app.monthly_debts,
            )
        )
        ltv = self.validation.validate_ltv(
            LTVRequest(
                loan_amount=app.loan_amount,
                appraised_value=app.property_value,
                purpose=app.purpose,
            )
        )

        factors: list[RiskFactor] = []
        score = 720
        if not dti.pass_total:
            factors.append(
                RiskFactor(
                    code="DTI",
                    description="Total DTI exceeds threshold",
                    severity="high",
                )
            )
            score -= 80
        elif dti.exception_required:
            factors.append(
                RiskFactor(
                    code="DTI_REVIEW",
                    description="DTI in manual review band",
                    severity="medium",
                )
            )
            score -= 40

        if not ltv.passed:
            factors.append(
                RiskFactor(
                    code="LTV",
                    description="LTV exceeds program cap",
                    severity="high",
                )
            )
            score -= 60

        if app.fico_score < 700:
            factors.append(
                RiskFactor(
                    code="FICO",
                    description="FICO below strong pricing tier",
                    severity="medium",
                )
            )
            score -= 30

        if score >= 680:
            tier = "low"
        elif score >= 600:
            tier = "medium"
        else:
            tier = "high"

        _, uv = self.metadata.underwriting()
        return RiskAssessmentResponse(
            risk_tier=tier,
            score=max(300, min(850, score)),
            factors=factors,
            metadata_versions={"underwriting": uv},
        )

from decimal import Decimal

from mortgage_platform.domain.models.mortgage import (
    DTIRequest,
    DTIResponse,
    LoanPurpose,
    LTVRequest,
    LTVResponse,
)
from mortgage_platform.infra.metadata_service import MetadataService


def _d(s: str) -> Decimal:
    return Decimal(s)


class ValidationService:
    def __init__(self, metadata: MetadataService | None = None) -> None:
        self.metadata = metadata or MetadataService()

    def validate_dti(self, req: DTIRequest) -> DTIResponse:
        uw, mv = self.metadata.underwriting()
        dti_cfg = uw["dti"]
        income = _d(req.gross_monthly_income)
        housing = _d(req.proposed_housing_payment)
        debts = _d(req.monthly_debts)
        if income <= 0:
            from mortgage_platform.domain.errors import DomainError

            raise DomainError("VALIDATION_ERROR", "gross_monthly_income must be positive")

        housing_ratio = housing / income
        total_dti = (housing + debts) / income
        max_h = Decimal(str(dti_cfg["housing_ratio_max"]))
        max_t = Decimal(str(dti_cfg["total_dti_max"]))
        review_above = Decimal(str(dti_cfg["exceptions"]["requires_manual_review_above"]))

        pass_housing = housing_ratio <= max_h
        pass_total = total_dti <= max_t
        exception_required = total_dti > review_above
        return DTIResponse(
            housing_ratio=f"{housing_ratio:.6f}",
            total_dti=f"{total_dti:.6f}",
            pass_housing=pass_housing,
            pass_total=pass_total,
            exception_required=exception_required,
            metadata_versions={"underwriting": mv},
        )

    def validate_ltv(self, req: LTVRequest) -> LTVResponse:
        uw, mv = self.metadata.underwriting()
        ltv_cfg = uw["ltv"]
        loan = _d(req.loan_amount)
        value = _d(req.appraised_value)
        if value <= 0:
            from mortgage_platform.domain.errors import DomainError

            raise DomainError("VALIDATION_ERROR", "appraised_value must be positive")
        ratio = loan / value
        if req.purpose == LoanPurpose.PURCHASE:
            max_allowed = Decimal(str(ltv_cfg["purchase_max"]))
            if ratio <= max_allowed:
                msg = "Purchase LTV within program maximum"
            else:
                msg = "LTV exceeds purchase maximum"
        elif req.purpose == LoanPurpose.CASH_OUT_REFINANCE:
            max_allowed = Decimal(str(ltv_cfg["cash_out_refinance_max"]))
            msg = (
                "Cash-out LTV within program maximum"
                if ratio <= max_allowed
                else "LTV exceeds cash-out refinance maximum"
            )
        else:
            max_allowed = Decimal(str(ltv_cfg["purchase_max"]))
            msg = (
                "Rate/term LTV evaluated against conforming limits "
                "(placeholder uses purchase_max)"
            )

        return LTVResponse(
            ltv=f"{ratio:.6f}",
            passed=ratio <= max_allowed,
            max_allowed=f"{max_allowed:.6f}",
            message=msg,
            metadata_versions={"underwriting": mv},
        )

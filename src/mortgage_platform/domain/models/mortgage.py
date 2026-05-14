from decimal import Decimal
from enum import Enum
from typing import Literal

from pydantic import BaseModel, Field, field_validator


class ProductType(str, Enum):
    FIXED_30 = "FIXED_30"
    ARM_5_1 = "ARM_5_1"
    OTHER = "OTHER"


class LoanPurpose(str, Enum):
    PURCHASE = "purchase"
    RATE_TERM_REFINANCE = "rate_term_refinance"
    CASH_OUT_REFINANCE = "cash_out_refinance"


def _decimal_str(v: str | Decimal | float | int) -> Decimal:
    if isinstance(v, Decimal):
        return v
    return Decimal(str(v))


class MortgageCalculateRequest(BaseModel):
    principal: str = Field(..., description="Loan principal in USD as decimal string")
    annual_interest_rate: str = Field(..., description="Annual note rate percent, e.g. 6.875")
    term_months: int = Field(..., ge=1, le=480)
    product_type: ProductType = ProductType.FIXED_30
    additional_costs_monthly: str | None = Field(
        default=None, description="Optional HOA + other non-escrow monthly"
    )
    property_tax_annual: str | None = None
    insurance_annual: str | None = None
    hoa_monthly: str | None = None

    @field_validator("principal", mode="before")
    @classmethod
    def principal_to_str(cls, v: object) -> str:
        return format(_decimal_str(v), "f")

    @field_validator("annual_interest_rate", mode="before")
    @classmethod
    def rate_to_str(cls, v: object) -> str:
        return format(_decimal_str(v), "f")


class MortgageCalculateResponse(BaseModel):
    emi: str
    monthly_piti: str | None = None
    total_payment: str
    total_interest: str
    warnings: list[str] = Field(default_factory=list)
    metadata_versions: dict[str, str] = Field(default_factory=dict)


class EMIRequest(BaseModel):
    principal: str
    annual_interest_rate: str
    term_months: int = Field(..., ge=1, le=480)


class EMIResponse(BaseModel):
    emi: str
    formula_version: str = "standard_amortizing_v1"
    metadata_versions: dict[str, str] = Field(default_factory=dict)


class AmortizationRequest(BaseModel):
    principal: str
    annual_interest_rate: str
    term_months: int = Field(..., ge=1, le=480)
    max_rows: int = Field(default=360, ge=1, le=480)


class AmortizationRow(BaseModel):
    period: int
    payment: str
    principal_part: str
    interest_part: str
    balance: str


class AmortizationResponse(BaseModel):
    schedule: list[AmortizationRow]
    metadata_versions: dict[str, str] = Field(default_factory=dict)


class RefinanceRequest(BaseModel):
    current_balance: str
    current_rate: str
    remaining_months: int = Field(..., ge=1)
    new_rate: str
    new_term_months: int = Field(..., ge=1)
    closing_costs: str


class RefinanceResponse(BaseModel):
    current_payment: str
    new_payment: str
    monthly_savings: str
    breakeven_months: str | None
    metadata_versions: dict[str, str] = Field(default_factory=dict)


class EscrowRequest(BaseModel):
    property_tax_annual: str
    insurance_annual: str
    hoa_monthly: str | None = None
    months_cushion: int = Field(default=2, ge=0, le=6)


class EscrowResponse(BaseModel):
    monthly_escrow: str
    initial_escrow_deposit: str
    metadata_versions: dict[str, str] = Field(default_factory=dict)


class DTIRequest(BaseModel):
    gross_monthly_income: str
    proposed_housing_payment: str
    monthly_debts: str


class DTIResponse(BaseModel):
    housing_ratio: str
    total_dti: str
    pass_housing: bool
    pass_total: bool
    exception_required: bool
    metadata_versions: dict[str, str] = Field(default_factory=dict)


class LTVRequest(BaseModel):
    loan_amount: str
    appraised_value: str
    purpose: LoanPurpose


class LTVResponse(BaseModel):
    ltv: str
    passed: bool
    max_allowed: str
    message: str
    metadata_versions: dict[str, str] = Field(default_factory=dict)


class EligibilityRequest(BaseModel):
    annual_income: str
    monthly_debts: str
    fico_score: int = Field(..., ge=300, le=850)
    loan_amount: str
    property_value: str
    purpose: LoanPurpose


class EligibilityResponse(BaseModel):
    eligible: bool
    reasons: list[str]
    recommended_products: list[str]
    metadata_versions: dict[str, str] = Field(default_factory=dict)


class ApplicationSnapshot(BaseModel):
    annual_income: str
    monthly_debts: str
    proposed_housing_payment: str
    fico_score: int
    loan_amount: str
    property_value: str
    purpose: LoanPurpose


class RiskAssessmentRequest(BaseModel):
    application: ApplicationSnapshot


class RiskFactor(BaseModel):
    code: str
    description: str
    severity: Literal["low", "medium", "high"]


class RiskAssessmentResponse(BaseModel):
    risk_tier: Literal["low", "medium", "high"]
    score: int
    factors: list[RiskFactor]
    metadata_versions: dict[str, str] = Field(default_factory=dict)


class UnderwritingSummaryRequest(BaseModel):
    application: ApplicationSnapshot


class UnderwritingSummaryResponse(BaseModel):
    structured_flags: list[str]
    narrative: str
    citations: list[dict] = Field(default_factory=list)
    metadata_versions: dict[str, str] = Field(default_factory=dict)


class ToolEnvelope(BaseModel):
    success: bool
    data: dict | None = None
    warnings: list[str] = Field(default_factory=list)
    metadata_versions: dict[str, str] = Field(default_factory=dict)
    correlation_id: str | None = None
    error: dict | None = None

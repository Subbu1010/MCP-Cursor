from decimal import ROUND_HALF_EVEN, Decimal

from mortgage_platform.domain.errors import DomainError
from mortgage_platform.domain.models.mortgage import (
    AmortizationRequest,
    AmortizationResponse,
    AmortizationRow,
    EMIRequest,
    EMIResponse,
    MortgageCalculateRequest,
    MortgageCalculateResponse,
)
from mortgage_platform.infra.metadata_service import MetadataService


def _d(s: str) -> Decimal:
    return Decimal(s)


def _money(d: Decimal) -> str:
    return str(d.quantize(Decimal("0.01"), rounding=ROUND_HALF_EVEN))


def monthly_payment(principal: Decimal, annual_rate_percent: Decimal, term_months: int) -> Decimal:
    if term_months <= 0:
        raise DomainError("RULE_VIOLATION", "term_months must be positive")
    if principal <= 0:
        raise DomainError("RULE_VIOLATION", "principal must be positive")
    r = annual_rate_percent / Decimal("100") / Decimal("12")
    n = Decimal(term_months)
    if r == 0:
        return (principal / n).quantize(Decimal("0.000001"))
    one_plus_r = (Decimal("1") + r) ** n
    payment = principal * (r * one_plus_r) / (one_plus_r - Decimal("1"))
    return payment.quantize(Decimal("0.000001"))


class MortgageCalculator:
    def __init__(self, metadata: MetadataService | None = None) -> None:
        self.metadata = metadata or MetadataService()

    def _bounds(self) -> tuple[dict, str]:
        return self.metadata.mortgage_calculator()

    def validate_principal_term(self, principal: Decimal, term_months: int) -> list[str]:
        bounds, _ = self._bounds()
        warnings: list[str] = []
        mn = Decimal(str(bounds["min_principal_usd"]))
        mx = Decimal(str(bounds["max_principal_usd"]))
        max_term = int(bounds["max_term_months"])
        if principal < mn or principal > mx:
            raise DomainError(
                "RULE_VIOLATION",
                "principal outside configured program bounds",
                {"min": str(mn), "max": str(mx)},
            )
        if term_months > max_term:
            raise DomainError(
                "RULE_VIOLATION",
                "term exceeds maximum",
                {"max_term_months": max_term},
            )
        return warnings

    def emi(self, req: EMIRequest) -> EMIResponse:
        bounds, mv = self._bounds()
        p = _d(req.principal)
        rate = _d(req.annual_interest_rate)
        self.validate_principal_term(p, req.term_months)
        pay = monthly_payment(p, rate, req.term_months)
        return EMIResponse(
            emi=_money(pay),
            metadata_versions={"mortgage_calculator": mv},
        )

    def calculate(self, req: MortgageCalculateRequest) -> MortgageCalculateResponse:
        bounds, mv = self._bounds()
        p = _d(req.principal)
        rate = _d(req.annual_interest_rate)
        self.validate_principal_term(p, req.term_months)
        pay = monthly_payment(p, rate, req.term_months)
        n = req.term_months
        total_payment = pay * Decimal(n)
        total_interest = total_payment - p
        warnings: list[str] = []

        tax_m = Decimal("0")
        ins_m = Decimal("0")
        hoa_m = Decimal("0")
        if req.property_tax_annual:
            tax_m = _d(req.property_tax_annual) / Decimal("12")
        if req.insurance_annual:
            ins_m = _d(req.insurance_annual) / Decimal("12")
        if req.hoa_monthly:
            hoa_m = _d(req.hoa_monthly)
        add_m = Decimal("0")
        if req.additional_costs_monthly:
            add_m = _d(req.additional_costs_monthly)

        piti = pay + tax_m + ins_m + hoa_m + add_m
        has_escrow = any(
            [
                req.property_tax_annual,
                req.insurance_annual,
                req.hoa_monthly,
                req.additional_costs_monthly,
            ]
        )
        meta_extra = bounds.get("rounding", "")
        return MortgageCalculateResponse(
            emi=_money(pay),
            monthly_piti=_money(piti) if has_escrow else None,
            total_payment=_money(total_payment),
            total_interest=_money(total_interest),
            warnings=warnings,
            metadata_versions={"mortgage_calculator": mv, "metadata_schema": meta_extra},
        )

    def amortization(self, req: AmortizationRequest) -> AmortizationResponse:
        bounds, mv = self._bounds()
        p = _d(req.principal)
        rate = _d(req.annual_interest_rate)
        self.validate_principal_term(p, req.term_months)
        pay = monthly_payment(p, rate, req.term_months)
        r = rate / Decimal("100") / Decimal("12")
        rows: list[AmortizationRow] = []
        bal = p
        for period in range(1, min(req.term_months, req.max_rows) + 1):
            interest = (bal * r).quantize(Decimal("0.000001"))
            principal_part = (pay - interest).quantize(Decimal("0.000001"))
            if principal_part > bal:
                principal_part = bal
            bal = (bal - principal_part).quantize(Decimal("0.000001"))
            rows.append(
                AmortizationRow(
                    period=period,
                    payment=_money(pay.quantize(Decimal("0.01"), ROUND_HALF_EVEN)),
                    principal_part=_money(
                        principal_part.quantize(Decimal("0.01"), ROUND_HALF_EVEN)
                    ),
                    interest_part=_money(interest.quantize(Decimal("0.01"), ROUND_HALF_EVEN)),
                    balance=_money(bal.quantize(Decimal("0.01"), ROUND_HALF_EVEN)),
                )
            )
            if bal <= 0:
                break
        return AmortizationResponse(schedule=rows, metadata_versions={"mortgage_calculator": mv})

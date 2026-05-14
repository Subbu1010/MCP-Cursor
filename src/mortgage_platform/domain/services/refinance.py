from decimal import ROUND_HALF_EVEN, Decimal

from mortgage_platform.domain.errors import DomainError
from mortgage_platform.domain.models.mortgage import RefinanceRequest, RefinanceResponse
from mortgage_platform.domain.services.calculator import monthly_payment
from mortgage_platform.infra.metadata_service import MetadataService


def _d(s: str) -> Decimal:
    return Decimal(s)


def _money(d: Decimal) -> str:
    return str(d.quantize(Decimal("0.01"), rounding=ROUND_HALF_EVEN))


class RefinanceService:
    def __init__(self, metadata: MetadataService | None = None) -> None:
        self.metadata = metadata or MetadataService()

    def analyze(self, req: RefinanceRequest) -> RefinanceResponse:
        bal = _d(req.current_balance)
        cur_rate = _d(req.current_rate)
        new_rate = _d(req.new_rate)
        costs = _d(req.closing_costs)
        if bal <= 0 or req.remaining_months <= 0 or req.new_term_months <= 0:
            raise DomainError("VALIDATION_ERROR", "balance and terms must be positive")

        cur_pay = monthly_payment(bal, cur_rate, req.remaining_months)
        new_pay = monthly_payment(bal + costs, new_rate, req.new_term_months)
        savings = cur_pay - new_pay
        breakeven: str | None = None
        if savings > 0:
            months = costs / savings
            breakeven = _money(months.quantize(Decimal("0.01"), ROUND_HALF_EVEN))
        elif savings == 0:
            breakeven = None
        else:
            breakeven = None

        _, mv = self.metadata.mortgage_calculator()
        return RefinanceResponse(
            current_payment=_money(cur_pay.quantize(Decimal("0.01"), ROUND_HALF_EVEN)),
            new_payment=_money(new_pay.quantize(Decimal("0.01"), ROUND_HALF_EVEN)),
            monthly_savings=_money(savings.quantize(Decimal("0.01"), ROUND_HALF_EVEN)),
            breakeven_months=breakeven,
            metadata_versions={"mortgage_calculator": mv},
        )

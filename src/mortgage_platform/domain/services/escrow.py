from decimal import ROUND_HALF_EVEN, Decimal

from mortgage_platform.domain.models.mortgage import EscrowRequest, EscrowResponse
from mortgage_platform.infra.metadata_service import MetadataService


def _d(s: str) -> Decimal:
    return Decimal(s)


def _money(d: Decimal) -> str:
    return str(d.quantize(Decimal("0.01"), rounding=ROUND_HALF_EVEN))


class EscrowService:
    def __init__(self, metadata: MetadataService | None = None) -> None:
        self.metadata = metadata or MetadataService()

    def estimate(self, req: EscrowRequest) -> EscrowResponse:
        tax_m = _d(req.property_tax_annual) / Decimal("12")
        ins_m = _d(req.insurance_annual) / Decimal("12")
        hoa = _d(req.hoa_monthly) if req.hoa_monthly else Decimal("0")
        monthly = tax_m + ins_m + hoa
        cushion = monthly * Decimal(req.months_cushion)
        _, mv = self.metadata.mortgage_calculator()
        return EscrowResponse(
            monthly_escrow=_money(monthly.quantize(Decimal("0.01"), ROUND_HALF_EVEN)),
            initial_escrow_deposit=_money(cushion.quantize(Decimal("0.01"), ROUND_HALF_EVEN)),
            metadata_versions={"mortgage_calculator": mv},
        )

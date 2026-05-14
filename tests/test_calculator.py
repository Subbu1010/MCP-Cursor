import pytest

from mortgage_platform.domain.models.mortgage import EMIRequest
from mortgage_platform.domain.services.calculator import MortgageCalculator


def test_emi_basic() -> None:
    calc = MortgageCalculator()
    out = calc.emi(EMIRequest(principal="300000", annual_interest_rate="6.0", term_months=360))
    from decimal import Decimal

    assert Decimal(out.emi) > Decimal("1500")
    assert "mortgage_calculator" in out.metadata_versions


def test_emi_invalid_principal() -> None:
    from mortgage_platform.domain.errors import DomainError

    calc = MortgageCalculator()
    with pytest.raises(DomainError):
        calc.emi(EMIRequest(principal="1000", annual_interest_rate="6.0", term_months=360))

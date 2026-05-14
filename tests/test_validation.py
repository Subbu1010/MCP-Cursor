from mortgage_platform.domain.models.mortgage import DTIRequest
from mortgage_platform.domain.services.validation import ValidationService


def test_dti_pass() -> None:
    v = ValidationService()
    out = v.validate_dti(
        DTIRequest(
            gross_monthly_income="10000",
            proposed_housing_payment="2000",
            monthly_debts="1500",
        )
    )
    assert out.pass_housing and out.pass_total

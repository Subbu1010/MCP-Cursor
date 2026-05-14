from pydantic import BaseModel, Field


class CustomerProfile(BaseModel):
    customer_id: str
    display_name: str
    annual_income_usd: int
    monthly_debts_usd: int
    fico_score: int
    employment_years: int
    state: str


class CustomerListResponse(BaseModel):
    customers: list[CustomerProfile]
    metadata_versions: dict[str, str] = Field(default_factory=dict)

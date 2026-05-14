from mcp.server.fastmcp import FastMCP

from mortgage_platform.mcp import invoke

mcp = FastMCP("mortgage-enterprise", json_response=True, stateless_http=True)


@mcp.tool()
def calculate_mortgage(
    principal: str,
    annual_interest_rate: str,
    term_months: int,
    product_type: str = "FIXED_30",
    additional_costs_monthly: str | None = None,
    property_tax_annual: str | None = None,
    insurance_annual: str | None = None,
    hoa_monthly: str | None = None,
) -> dict:
    """Compute EMI, total interest, and optional PITI components from loan terms."""
    return invoke.calculate_mortgage(
        {
            "principal": principal,
            "annual_interest_rate": annual_interest_rate,
            "term_months": term_months,
            "product_type": product_type,
            "additional_costs_monthly": additional_costs_monthly,
            "property_tax_annual": property_tax_annual,
            "insurance_annual": insurance_annual,
            "hoa_monthly": hoa_monthly,
        }
    )


@mcp.tool()
def calculate_emi(principal: str, annual_interest_rate: str, term_months: int) -> dict:
    """Calculate monthly principal and interest (EMI) for an amortizing loan."""
    return invoke.calculate_emi(
        {
            "principal": principal,
            "annual_interest_rate": annual_interest_rate,
            "term_months": term_months,
        }
    )


@mcp.tool()
def get_interest_rates(region_code: str | None = None) -> dict:
    """Return configured mortgage product rate sheet (metadata-driven)."""
    return invoke.get_interest_rates({"region_code": region_code})


@mcp.tool()
def validate_dti(
    gross_monthly_income: str,
    proposed_housing_payment: str,
    monthly_debts: str,
) -> dict:
    """Validate front-end and back-end DTI against underwriting metadata."""
    return invoke.validate_dti(
        {
            "gross_monthly_income": gross_monthly_income,
            "proposed_housing_payment": proposed_housing_payment,
            "monthly_debts": monthly_debts,
        }
    )


@mcp.tool()
def validate_ltv(loan_amount: str, appraised_value: str, purpose: str) -> dict:
    """Validate LTV against program caps for purchase or refinance purpose."""
    return invoke.validate_ltv(
        {
            "loan_amount": loan_amount,
            "appraised_value": appraised_value,
            "purpose": purpose,
        }
    )


@mcp.tool()
def generate_amortization(
    principal: str,
    annual_interest_rate: str,
    term_months: int,
    max_rows: int = 360,
) -> dict:
    """Generate amortization schedule rows up to max_rows."""
    return invoke.generate_amortization(
        {
            "principal": principal,
            "annual_interest_rate": annual_interest_rate,
            "term_months": term_months,
            "max_rows": max_rows,
        }
    )


@mcp.tool()
async def mortgage_policy_search(query: str, top_k: int = 8) -> dict:
    """Semantic search over ingested mortgage policy documents (FAISS + Gemini embeddings)."""
    return await invoke.mortgage_policy_search({"query": query, "top_k": top_k})


@mcp.tool()
async def mortgage_document_qa(question: str, jurisdiction: str | None = None) -> dict:
    """Answer a question using RAG with citations; requires Gemini for generation."""
    return await invoke.mortgage_document_qa({"question": question, "jurisdiction": jurisdiction})


@mcp.tool()
def refinance_analysis(
    current_balance: str,
    current_rate: str,
    remaining_months: int,
    new_rate: str,
    new_term_months: int,
    closing_costs: str,
) -> dict:
    """Compare current vs proposed financing and estimate monthly savings and breakeven."""
    return invoke.refinance_analysis(
        {
            "current_balance": current_balance,
            "current_rate": current_rate,
            "remaining_months": remaining_months,
            "new_rate": new_rate,
            "new_term_months": new_term_months,
            "closing_costs": closing_costs,
        }
    )


@mcp.tool()
async def underwriting_summary(application: dict) -> dict:
    """Produce structured flags and narrative underwriting summary (LLM + rules + RAG)."""
    return await invoke.underwriting_summary({"application": application})


@mcp.tool()
def risk_assessment(application: dict) -> dict:
    """Return internal risk tier and contributing factors from application snapshot."""
    return invoke.risk_assessment({"application": application})


@mcp.tool()
def eligibility_check(
    annual_income: str,
    monthly_debts: str,
    fico_score: int,
    loan_amount: str,
    property_value: str,
    purpose: str,
) -> dict:
    """Composite eligibility using DTI/LTV/FICO heuristics against metadata."""
    return invoke.eligibility_check(
        {
            "annual_income": annual_income,
            "monthly_debts": monthly_debts,
            "fico_score": fico_score,
            "loan_amount": loan_amount,
            "property_value": property_value,
            "purpose": purpose,
        }
    )


@mcp.tool()
def escrow_estimation(
    property_tax_annual: str,
    insurance_annual: str,
    hoa_monthly: str | None = None,
    months_cushion: int = 2,
) -> dict:
    """Estimate monthly escrow and initial cushion deposit."""
    return invoke.escrow_estimation(
        {
            "property_tax_annual": property_tax_annual,
            "insurance_annual": insurance_annual,
            "hoa_monthly": hoa_monthly,
            "months_cushion": months_cushion,
        }
    )

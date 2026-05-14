"""Shared MCP / HTTP bridge dispatch for mortgage tools."""

import uuid
from typing import Any

from mortgage_platform.domain.errors import DomainError
from mortgage_platform.domain.models.mortgage import (
    AmortizationRequest,
    ApplicationSnapshot,
    DTIRequest,
    EligibilityRequest,
    EMIRequest,
    EscrowRequest,
    LoanPurpose,
    LTVRequest,
    MortgageCalculateRequest,
    ProductType,
    RefinanceRequest,
    RiskAssessmentRequest,
    UnderwritingSummaryRequest,
)
from mortgage_platform.domain.models.rag import RagQARequest
from mortgage_platform.domain.services.calculator import MortgageCalculator
from mortgage_platform.domain.services.eligibility import EligibilityService
from mortgage_platform.domain.services.escrow import EscrowService
from mortgage_platform.domain.services.rates import RateService
from mortgage_platform.domain.services.refinance import RefinanceService
from mortgage_platform.domain.services.risk import RiskService
from mortgage_platform.domain.services.underwriting import UnderwritingService
from mortgage_platform.domain.services.validation import ValidationService
from mortgage_platform.rag.rag_service import RagService

_calc = MortgageCalculator()
_val = ValidationService()
_rates = RateService()
_refi = RefinanceService()
_escrow = EscrowService()
_elig = EligibilityService()
_risk = RiskService()
_uw = UnderwritingService()
_rag = RagService()


def _cid() -> str:
    return str(uuid.uuid4())


def _ok(data: dict[str, Any], versions: dict[str, str] | None = None) -> dict[str, Any]:
    return {
        "success": True,
        "data": data,
        "warnings": [],
        "metadata_versions": versions or {},
        "correlation_id": _cid(),
        "error": None,
    }


def _err(code: str, message: str, details: dict | None = None) -> dict[str, Any]:
    return {
        "success": False,
        "data": None,
        "warnings": [],
        "metadata_versions": {},
        "correlation_id": _cid(),
        "error": {"code": code, "message": message, "details": details or {}},
    }


def calculate_mortgage(arguments: dict[str, Any]) -> dict[str, Any]:
    try:
        try:
            pt = ProductType(arguments.get("product_type", "FIXED_30"))
        except ValueError:
            return _err("VALIDATION_ERROR", "invalid product_type")
        req = MortgageCalculateRequest(
            principal=arguments["principal"],
            annual_interest_rate=arguments["annual_interest_rate"],
            term_months=int(arguments["term_months"]),
            product_type=pt,
            additional_costs_monthly=arguments.get("additional_costs_monthly"),
            property_tax_annual=arguments.get("property_tax_annual"),
            insurance_annual=arguments.get("insurance_annual"),
            hoa_monthly=arguments.get("hoa_monthly"),
        )
        out = _calc.calculate(req)
        return _ok(out.model_dump(), out.metadata_versions)
    except DomainError as e:
        return _err(e.code, e.message, e.details)
    except Exception as e:
        return _err("INTERNAL", str(e))


def calculate_emi(arguments: dict[str, Any]) -> dict[str, Any]:
    try:
        out = _calc.emi(
            EMIRequest(
                principal=arguments["principal"],
                annual_interest_rate=arguments["annual_interest_rate"],
                term_months=int(arguments["term_months"]),
            )
        )
        return _ok(out.model_dump(), out.metadata_versions)
    except DomainError as e:
        return _err(e.code, e.message, e.details)
    except Exception as e:
        return _err("INTERNAL", str(e))


def get_interest_rates(arguments: dict[str, Any]) -> dict[str, Any]:
    out = _rates.get_rates(region_code=arguments.get("region_code"))
    return _ok(out.model_dump(), out.metadata_versions)


def validate_dti(arguments: dict[str, Any]) -> dict[str, Any]:
    try:
        out = _val.validate_dti(
            DTIRequest(
                gross_monthly_income=arguments["gross_monthly_income"],
                proposed_housing_payment=arguments["proposed_housing_payment"],
                monthly_debts=arguments["monthly_debts"],
            )
        )
        return _ok(out.model_dump(), out.metadata_versions)
    except DomainError as e:
        return _err(e.code, e.message, e.details)


def validate_ltv(arguments: dict[str, Any]) -> dict[str, Any]:
    try:
        out = _val.validate_ltv(
            LTVRequest(
                loan_amount=arguments["loan_amount"],
                appraised_value=arguments["appraised_value"],
                purpose=LoanPurpose(arguments["purpose"]),
            )
        )
        return _ok(out.model_dump(), out.metadata_versions)
    except DomainError as e:
        return _err(e.code, e.message, e.details)
    except ValueError as e:
        return _err("VALIDATION_ERROR", str(e))


def generate_amortization(arguments: dict[str, Any]) -> dict[str, Any]:
    try:
        out = _calc.amortization(
            AmortizationRequest(
                principal=arguments["principal"],
                annual_interest_rate=arguments["annual_interest_rate"],
                term_months=int(arguments["term_months"]),
                max_rows=int(arguments.get("max_rows", 360)),
            )
        )
        return _ok(out.model_dump(), out.metadata_versions)
    except DomainError as e:
        return _err(e.code, e.message, e.details)


async def mortgage_policy_search(arguments: dict[str, Any]) -> dict[str, Any]:
    res = await _rag.search(query=arguments["query"], top_k=int(arguments.get("top_k", 8)))
    return _ok({"chunks": [c.model_dump() for c in res.chunks]}, {})


async def mortgage_document_qa(arguments: dict[str, Any]) -> dict[str, Any]:
    out = await _rag.qa(
        RagQARequest(
            question=arguments["question"],
            jurisdiction=arguments.get("jurisdiction"),
        )
    )
    return _ok(out.model_dump(), {})


def refinance_analysis(arguments: dict[str, Any]) -> dict[str, Any]:
    try:
        out = _refi.analyze(
            RefinanceRequest(
                current_balance=arguments["current_balance"],
                current_rate=arguments["current_rate"],
                remaining_months=int(arguments["remaining_months"]),
                new_rate=arguments["new_rate"],
                new_term_months=int(arguments["new_term_months"]),
                closing_costs=arguments["closing_costs"],
            )
        )
        return _ok(out.model_dump(), out.metadata_versions)
    except DomainError as e:
        return _err(e.code, e.message, e.details)


async def underwriting_summary(arguments: dict[str, Any]) -> dict[str, Any]:
    try:
        app = ApplicationSnapshot.model_validate(arguments["application"])
        out = await _uw.summary(UnderwritingSummaryRequest(application=app))
        return _ok(out.model_dump(), out.metadata_versions)
    except DomainError as e:
        return _err(e.code, e.message, e.details)
    except Exception as e:
        return _err("VALIDATION_ERROR", str(e))


def risk_assessment(arguments: dict[str, Any]) -> dict[str, Any]:
    try:
        app = ApplicationSnapshot.model_validate(arguments["application"])
        out = _risk.assess(RiskAssessmentRequest(application=app))
        return _ok(out.model_dump(), out.metadata_versions)
    except Exception as e:
        return _err("VALIDATION_ERROR", str(e))


def eligibility_check(arguments: dict[str, Any]) -> dict[str, Any]:
    try:
        out = _elig.check(
            EligibilityRequest(
                annual_income=arguments["annual_income"],
                monthly_debts=arguments["monthly_debts"],
                fico_score=int(arguments["fico_score"]),
                loan_amount=arguments["loan_amount"],
                property_value=arguments["property_value"],
                purpose=LoanPurpose(arguments["purpose"]),
            )
        )
        return _ok(out.model_dump(), out.metadata_versions)
    except DomainError as e:
        return _err(e.code, e.message, e.details)
    except ValueError as e:
        return _err("VALIDATION_ERROR", str(e))


def escrow_estimation(arguments: dict[str, Any]) -> dict[str, Any]:
    out = _escrow.estimate(
        EscrowRequest(
            property_tax_annual=arguments["property_tax_annual"],
            insurance_annual=arguments["insurance_annual"],
            hoa_monthly=arguments.get("hoa_monthly"),
            months_cushion=int(arguments.get("months_cushion", 2)),
        )
    )
    return _ok(out.model_dump(), out.metadata_versions)


TOOL_HANDLERS: dict[str, Any] = {
    "calculate_mortgage": calculate_mortgage,
    "calculate_emi": calculate_emi,
    "get_interest_rates": get_interest_rates,
    "validate_dti": validate_dti,
    "validate_ltv": validate_ltv,
    "generate_amortization": generate_amortization,
    "mortgage_policy_search": mortgage_policy_search,
    "mortgage_document_qa": mortgage_document_qa,
    "refinance_analysis": refinance_analysis,
    "underwriting_summary": underwriting_summary,
    "risk_assessment": risk_assessment,
    "eligibility_check": eligibility_check,
    "escrow_estimation": escrow_estimation,
}


async def invoke_tool(name: str, arguments: dict[str, Any]) -> dict[str, Any]:
    handler = TOOL_HANDLERS.get(name)
    if handler is None:
        return _err("NOT_FOUND", f"unknown tool: {name}")
    import inspect

    if inspect.iscoroutinefunction(handler):
        return await handler(arguments)
    return handler(arguments)

from __future__ import annotations

from decimal import Decimal, ROUND_HALF_UP
from typing import List

from app.ml.risk_engine import risk_engine
from app.schemas.schemas import EligibilityCheckRequest, EligibilityCheckResponse
from app.services.emi_service import calculate_emi_and_schedule


TWO_PLACES = Decimal("0.01")


def _q(val: Decimal) -> Decimal:
    return val.quantize(TWO_PLACES, rounding=ROUND_HALF_UP)


def analyze_eligibility(payload: EligibilityCheckRequest) -> EligibilityCheckResponse:
    emi_result = calculate_emi_and_schedule(
        principal=payload.requested_loan_amount,
        annual_interest_rate=payload.interest_rate,
        tenure_months=payload.loan_tenure_months,
    )
    estimated_emi = emi_result.monthly_emi

    income = payload.monthly_income
    existing_emi = payload.existing_monthly_emi
    expenses = payload.monthly_expenses

    dti = (existing_emi / income).quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)
    total_debt_service = ((existing_emi + estimated_emi) / income).quantize(
        Decimal("0.0001"), rounding=ROUND_HALF_UP
    )
    lti = (payload.requested_loan_amount / (income * Decimal("12"))).quantize(
        Decimal("0.0001"), rounding=ROUND_HALF_UP
    )

    disposable = _q(income - expenses - existing_emi)
    post_emi_surplus = _q(disposable - estimated_emi)
    repayment_burden_pct = round(float(total_debt_service * Decimal("100")), 2)

    risk_out = risk_engine.assess(
        monthly_income=income,
        monthly_expenses=expenses,
        existing_emi=existing_emi,
        credit_score=payload.credit_score,
        requested_loan_amount=payload.requested_loan_amount,
        loan_tenure=payload.loan_tenure_months,
        employment_duration=payload.employment_duration_months,
        employment_type=payload.employment_type,
    )

    warnings: List[str] = []
    if dti > Decimal("0.35"):
        warnings.append(
            f"The applicant has a high existing debt burden (existing DTI {float(dti):.1%})."
        )
    if total_debt_service > Decimal("0.50"):
        warnings.append(
            f"Combined debt servicing (existing EMI + estimated new EMI) reaches {repayment_burden_pct:.1f}% of monthly income."
        )
    if post_emi_surplus <= Decimal("0.00"):
        warnings.append(
            "Estimated EMI exceeds remaining disposable monthly income after expenses and existing EMIs."
        )
    elif post_emi_surplus < income * Decimal("0.15"):
        warnings.append(
            "The repayment burden may leave limited disposable income for unexpected expenses."
        )
    if lti > Decimal("3.5"):
        warnings.append(
            f"The requested loan amount is large relative to annual income ({float(lti):.2f}x)."
        )
    if payload.credit_score < 640:
        warnings.append(
            f"Credit score ({payload.credit_score}) is below typical prime lending benchmarks."
        )
    if risk_out.risk_category == "high":
        warnings.append(
            f"The estimated default probability is elevated ({risk_out.default_probability:.1%})."
        )

    verification_steps: List[str] = [
        "Verify recent 3-6 months of salary slips or bank statements for income confirmation.",
        "Confirm active liabilities and existing EMI obligations via credit bureau inquiry.",
    ]
    if payload.employment_type in ("self_employed", "business_owner", "freelancer"):
        verification_steps.append(
            "Additional income documentation (2 years of tax returns / audited financials) may be useful."
        )
    if post_emi_surplus < income * Decimal("0.15"):
        verification_steps.append(
            "Consider testing a longer tenure or lower requested principal to improve monthly surplus."
        )

    if post_emi_surplus <= 0 or total_debt_service > Decimal("0.55") or risk_out.risk_category == "high":
        indicative_status = "high_burden"
    elif warnings or risk_out.risk_category == "medium":
        indicative_status = "review_required"
    else:
        indicative_status = "favorable"

    return EligibilityCheckResponse(
        debt_to_income_ratio=dti,
        total_debt_service_ratio=total_debt_service,
        estimated_emi=estimated_emi,
        disposable_monthly_income=disposable,
        post_emi_surplus=post_emi_surplus,
        loan_to_income_ratio=lti,
        repayment_burden_percent=repayment_burden_pct,
        indicative_status=indicative_status,  # type: ignore[arg-type]
        risk_assessment=risk_out,
        financial_warnings=warnings,
        verification_steps=verification_steps,
        disclaimer=(
            "Indicative educational affordability & synthetic risk estimate only. "
            "This result is NOT a loan offer or guaranteed loan approval; final credit decisions require "
            "regulated human underwriting and verified documentation."
        ),
    )

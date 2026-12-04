from __future__ import annotations

import calendar
from datetime import date
from decimal import Decimal, ROUND_HALF_UP
from typing import List, Optional

from app.schemas.schemas import AmortizationRow, EMICalculateResponse


TWO_PLACES = Decimal("0.01")


def _q(val: Decimal) -> Decimal:
    return val.quantize(TWO_PLACES, rounding=ROUND_HALF_UP)


def add_months(start: date, months: int) -> date:
    month_index = start.month - 1 + months
    year = start.year + month_index // 12
    month = month_index % 12 + 1
    last_day = calendar.monthrange(year, month)[1]
    return date(year, month, min(start.day, last_day))


def calculate_emi_and_schedule(
    principal: Decimal,
    annual_interest_rate: Decimal,
    tenure_months: int,
    start_date: Optional[date] = None,
) -> EMICalculateResponse:
    """
    Calculate monthly EMI and full amortization schedule.

    Formula: EMI = P * R * (1 + R)^N / ((1 + R)^N - 1)
    Handles zero-interest loans cleanly (EMI = P / N).
    """
    if principal <= 0:
        raise ValueError("Principal must be positive")
    if annual_interest_rate < 0:
        raise ValueError("Annual interest rate cannot be negative")
    if tenure_months <= 0:
        raise ValueError("Tenure months must be positive")

    base_date = start_date or date.today()
    p = Decimal(principal)
    n = int(tenure_months)

    if annual_interest_rate == 0:
        raw_emi = p / Decimal(n)
        monthly_emi = _q(raw_emi)
        monthly_rate = Decimal("0")
    else:
        monthly_rate = Decimal(annual_interest_rate) / Decimal("1200")
        one_plus_r_pow_n = (Decimal("1") + monthly_rate) ** n
        raw_emi = p * monthly_rate * one_plus_r_pow_n / (one_plus_r_pow_n - Decimal("1"))
        monthly_emi = _q(raw_emi)

    schedule: List[AmortizationRow] = []
    balance = _q(p)
    total_interest = Decimal("0.00")
    total_paid = Decimal("0.00")

    for i in range(1, n + 1):
        due = add_months(base_date, i)
        opening = balance
        interest_comp = _q(opening * monthly_rate) if monthly_rate > 0 else Decimal("0.00")

        if i == n:
            principal_comp = opening
            emi_actual = _q(principal_comp + interest_comp)
            closing = Decimal("0.00")
        else:
            principal_comp = _q(monthly_emi - interest_comp)
            if principal_comp > opening:
                principal_comp = opening
            emi_actual = _q(principal_comp + interest_comp)
            closing = _q(opening - principal_comp)

        total_interest += interest_comp
        total_paid += emi_actual

        schedule.append(
            AmortizationRow(
                installment_number=i,
                payment_date=due,
                opening_balance=opening,
                emi_amount=emi_actual,
                principal_component=principal_comp,
                interest_component=interest_comp,
                closing_balance=closing,
            )
        )
        balance = closing

    total_interest = _q(total_interest)
    total_repayment = _q(total_paid)
    principal_q = _q(p)

    if total_repayment > 0:
        principal_pct = round(float(principal_q / total_repayment * Decimal("100")), 2)
        interest_pct = round(100.0 - principal_pct, 2)
    else:
        principal_pct = 100.0
        interest_pct = 0.0

    return EMICalculateResponse(
        principal=principal_q,
        annual_interest_rate=Decimal(annual_interest_rate).quantize(TWO_PLACES),
        tenure_months=n,
        monthly_emi=monthly_emi,
        total_interest=total_interest,
        total_repayment=total_repayment,
        interest_percentage=interest_pct,
        principal_percentage=principal_pct,
        schedule=schedule,
    )

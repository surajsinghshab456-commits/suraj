from __future__ import annotations

import uuid
from datetime import date, datetime, timezone
from decimal import Decimal, ROUND_HALF_UP
from typing import Optional

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.models import Loan, LoanApplication, Repayment, RepaymentSchedule, User
from app.services.emi_service import calculate_emi_and_schedule
from app.services.notification_service import create_notification


TWO_PLACES = Decimal("0.01")


def _q(val: Decimal) -> Decimal:
    return val.quantize(TWO_PLACES, rounding=ROUND_HALF_UP)


def generate_code(prefix: str) -> str:
    year = datetime.now(timezone.utc).year
    suffix = uuid.uuid4().hex[:6].upper()
    return f"{prefix}-{year}-{suffix}"


def refresh_overdue_statuses(db: Session, loan_id: Optional[int] = None) -> int:
    """Mark unpaid past-due installments as overdue."""
    today = date.today()
    q = db.query(RepaymentSchedule).filter(
        RepaymentSchedule.due_date < today,
        RepaymentSchedule.status.in_(["upcoming", "partially_paid"]),
    )
    if loan_id is not None:
        q = q.filter(RepaymentSchedule.loan_id == loan_id)

    rows = q.all()
    count = 0
    for row in rows:
        if row.status != "overdue":
            row.status = "overdue"
            count += 1
    if count:
        db.flush()
    return count


def disburse_loan_from_application(
    db: Session,
    application: LoanApplication,
    disbursed_at: Optional[datetime] = None,
) -> Loan:
    if application.loan is not None:
        return application.loan

    disb_dt = disbursed_at or datetime.now(timezone.utc)
    emi_calc = calculate_emi_and_schedule(
        principal=Decimal(application.requested_amount),
        annual_interest_rate=Decimal(application.interest_rate),
        tenure_months=int(application.requested_tenure_months),
        start_date=disb_dt.date(),
    )

    loan = Loan(
        loan_number=generate_code("LN"),
        application_id=application.id,
        customer_id=application.customer_id,
        loan_product_id=application.loan_product_id,
        principal_amount=emi_calc.principal,
        interest_rate=emi_calc.annual_interest_rate,
        tenure_months=emi_calc.tenure_months,
        monthly_emi=emi_calc.monthly_emi,
        total_interest_payable=emi_calc.total_interest,
        total_repayment_amount=emi_calc.total_repayment,
        outstanding_principal=emi_calc.principal,
        outstanding_interest=emi_calc.total_interest,
        status="active",
        disbursed_at=disb_dt,
        next_due_date=emi_calc.schedule[0].payment_date if emi_calc.schedule else None,
    )
    db.add(loan)
    db.flush()

    for row in emi_calc.schedule:
        sched = RepaymentSchedule(
            loan_id=loan.id,
            installment_number=row.installment_number,
            due_date=row.payment_date,
            opening_balance=row.opening_balance,
            emi_amount=row.emi_amount,
            principal_component=row.principal_component,
            interest_component=row.interest_component,
            closing_balance=row.closing_balance,
            paid_amount=Decimal("0.00"),
            status="upcoming",
        )
        db.add(sched)

    db.flush()
    return loan


def record_repayment(
    db: Session,
    *,
    loan: Loan,
    amount_paid: Decimal,
    recorded_by: User,
    schedule_id: Optional[int] = None,
    payment_method: str = "simulated_ach",
    notes: str = "",
    payment_date: Optional[datetime] = None,
) -> Repayment:
    if loan.status == "closed":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot record repayment on a closed loan.",
        )

    total_outstanding = _q(Decimal(loan.outstanding_principal) + Decimal(loan.outstanding_interest))
    amt = _q(Decimal(amount_paid))
    if amt <= Decimal("0.00"):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Repayment amount must be positive.")
    if amt > total_outstanding + Decimal("0.01"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Amount exceeds total remaining balance (${total_outstanding:,.2f}).",
        )
    if amt > total_outstanding:
        amt = total_outstanding

    schedules = (
        db.query(RepaymentSchedule)
        .filter(
            RepaymentSchedule.loan_id == loan.id,
            RepaymentSchedule.status != "paid",
        )
        .order_by(RepaymentSchedule.installment_number.asc())
        .all()
    )

    if schedule_id is not None:
        target = next((s for s in schedules if s.id == schedule_id), None)
        if target is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Specified unpaid installment schedule not found for this loan.",
            )
        # Put selected schedule first, followed by subsequent unpaid ones if overpayment
        schedules = [target] + [s for s in schedules if s.id != target.id]

    remaining_to_apply = amt
    total_interest_paid = Decimal("0.00")
    total_principal_paid = Decimal("0.00")
    primary_schedule_id = schedules[0].id if schedules else None
    pay_dt = payment_date or datetime.now(timezone.utc)

    for sched in schedules:
        if remaining_to_apply <= Decimal("0.00"):
            break

        sched_due = _q(Decimal(sched.emi_amount) - Decimal(sched.paid_amount))
        if sched_due <= Decimal("0.00"):
            sched.status = "paid"
            continue

        apply_here = min(remaining_to_apply, sched_due)

        # Allocate proportionally/interest-first within this installment
        already_paid = Decimal(sched.paid_amount)
        interest_already_covered = min(already_paid, Decimal(sched.interest_component))
        interest_remaining = _q(Decimal(sched.interest_component) - interest_already_covered)

        interest_portion = min(apply_here, interest_remaining)
        principal_portion = _q(apply_here - interest_portion)

        # Guard rounding vs remaining principal in this installment
        principal_already_covered = _q(already_paid - interest_already_covered)
        principal_remaining = _q(Decimal(sched.principal_component) - principal_already_covered)
        if principal_portion > principal_remaining:
            principal_portion = principal_remaining

        sched.paid_amount = _q(already_paid + apply_here)
        if sched.paid_amount >= Decimal(sched.emi_amount) - Decimal("0.01"):
            sched.paid_amount = Decimal(sched.emi_amount)
            sched.status = "paid"
            sched.paid_at = pay_dt
        else:
            sched.status = "partially_paid"

        total_interest_paid += interest_portion
        total_principal_paid += principal_portion
        remaining_to_apply = _q(remaining_to_apply - apply_here)

    # Apply any remaining prepayment directly to outstanding principal
    if remaining_to_apply > Decimal("0.00"):
        extra_principal = min(remaining_to_apply, Decimal(loan.outstanding_principal) - total_principal_paid)
        if extra_principal > Decimal("0.00"):
            total_principal_paid = _q(total_principal_paid + extra_principal)
            remaining_to_apply = _q(remaining_to_apply - extra_principal)
        if remaining_to_apply > Decimal("0.00"):
            total_interest_paid = _q(total_interest_paid + remaining_to_apply)

    total_principal_paid = _q(total_principal_paid)
    total_interest_paid = _q(total_interest_paid)

    loan.outstanding_principal = max(Decimal("0.00"), _q(Decimal(loan.outstanding_principal) - total_principal_paid))
    loan.outstanding_interest = max(Decimal("0.00"), _q(Decimal(loan.outstanding_interest) - total_interest_paid))

    next_unpaid = (
        db.query(RepaymentSchedule)
        .filter(RepaymentSchedule.loan_id == loan.id, RepaymentSchedule.status != "paid")
        .order_by(RepaymentSchedule.installment_number.asc())
        .first()
    )

    if loan.outstanding_principal <= Decimal("0.00") or next_unpaid is None:
        loan.outstanding_principal = Decimal("0.00")
        loan.outstanding_interest = Decimal("0.00")
        loan.status = "closed"
        loan.next_due_date = None
        if loan.application:
            loan.application.status = "closed"
            history = list(loan.application.status_history or [])
            history.append(
                {
                    "status": "closed",
                    "timestamp": pay_dt.isoformat(),
                    "changed_by": recorded_by.full_name,
                    "note": "Loan fully repaid and closed.",
                }
            )
            loan.application.status_history = history
    else:
        loan.next_due_date = next_unpaid.due_date

    repayment = Repayment(
        receipt_number=generate_code("RCP"),
        loan_id=loan.id,
        schedule_id=primary_schedule_id,
        customer_id=loan.customer_id,
        amount_paid=amt,
        principal_paid=total_principal_paid,
        interest_paid=total_interest_paid,
        payment_date=pay_dt,
        payment_method=payment_method,
        notes=notes,
        recorded_by_id=recorded_by.id,
    )
    db.add(repayment)

    create_notification(
        db,
        user_id=loan.customer_id,
        title=f"Simulated Repayment Recorded ({loan.loan_number})",
        message=f"Payment of ${amt:,.2f} recorded (Receipt {repayment.receipt_number}). Remaining principal: ${loan.outstanding_principal:,.2f}.",
        category="repayment",
        link_url=f"/loans/{loan.id}",
    )

    db.flush()
    return repayment

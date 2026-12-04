from __future__ import annotations

from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models import Loan, RepaymentSchedule, User
from app.schemas.schemas import LoanOut
from app.services.loan_service import refresh_overdue_statuses


router = APIRouter(prefix="/loans", tags=["Loans"])


def _serialize_loan(db: Session, loan: Loan) -> LoanOut:
    overdue_count = (
        db.query(RepaymentSchedule)
        .filter(RepaymentSchedule.loan_id == loan.id, RepaymentSchedule.status == "overdue")
        .count()
    )
    return LoanOut(
        id=loan.id,
        loan_number=loan.loan_number,
        application_id=loan.application_id,
        customer_id=loan.customer_id,
        customer_name=loan.customer.full_name if loan.customer else None,
        loan_product_id=loan.loan_product_id,
        loan_product_name=loan.loan_product.name if loan.loan_product else None,
        loan_type=loan.loan_product.loan_type if loan.loan_product else None,
        principal_amount=loan.principal_amount,
        interest_rate=loan.interest_rate,
        tenure_months=loan.tenure_months,
        monthly_emi=loan.monthly_emi,
        total_interest_payable=loan.total_interest_payable,
        total_repayment_amount=loan.total_repayment_amount,
        outstanding_principal=loan.outstanding_principal,
        outstanding_interest=loan.outstanding_interest,
        status=loan.status,
        disbursed_at=loan.disbursed_at,
        next_due_date=loan.next_due_date,
        overdue_count=overdue_count,
    )


@router.get("", response_model=List[LoanOut])
def list_loans(
    status_filter: Optional[str] = Query(default=None, alias="status"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    refresh_overdue_statuses(db)
    db.commit()

    q = db.query(Loan)
    if current_user.role == "customer":
        q = q.filter(Loan.customer_id == current_user.id)
    if status_filter:
        q = q.filter(Loan.status == status_filter)

    loans = q.order_by(Loan.disbursed_at.desc()).all()
    return [_serialize_loan(db, l) for l in loans]


@router.get("/{loan_id}", response_model=LoanOut)
def get_loan(
    loan_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    loan = db.query(Loan).filter(Loan.id == loan_id).first()
    if not loan:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Loan not found.")
    if current_user.role == "customer" and loan.customer_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied.")

    refresh_overdue_statuses(db, loan_id=loan.id)
    db.commit()
    return _serialize_loan(db, loan)

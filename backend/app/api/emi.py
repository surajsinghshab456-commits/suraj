from __future__ import annotations

from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models import Loan, RepaymentSchedule, User
from app.schemas.schemas import EMICalculateRequest, EMICalculateResponse, RepaymentScheduleOut
from app.services.emi_service import calculate_emi_and_schedule
from app.services.loan_service import refresh_overdue_statuses


router = APIRouter(prefix="/emi", tags=["EMI Calculator"])


@router.post("/calculate", response_model=EMICalculateResponse)
def calculate_emi(payload: EMICalculateRequest):
    return calculate_emi_and_schedule(
        principal=payload.principal,
        annual_interest_rate=payload.annual_interest_rate,
        tenure_months=payload.tenure_months,
        start_date=payload.start_date,
    )


@router.get("/{loan_id}/schedule", response_model=List[RepaymentScheduleOut])
def get_loan_schedule(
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

    schedules = (
        db.query(RepaymentSchedule)
        .filter(RepaymentSchedule.loan_id == loan.id)
        .order_by(RepaymentSchedule.installment_number.asc())
        .all()
    )
    return [RepaymentScheduleOut.model_validate(s) for s in schedules]

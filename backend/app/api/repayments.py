from __future__ import annotations

from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models import Loan, Repayment, User
from app.schemas.schemas import RepaymentCreate, RepaymentOut
from app.services.audit_service import log_audit_event
from app.services.loan_service import record_repayment


router = APIRouter(prefix="/repayments", tags=["Repayments"])


def _serialize_repayment(rep: Repayment) -> RepaymentOut:
    return RepaymentOut(
        id=rep.id,
        receipt_number=rep.receipt_number,
        loan_id=rep.loan_id,
        loan_number=rep.loan.loan_number if rep.loan else None,
        schedule_id=rep.schedule_id,
        customer_id=rep.customer_id,
        customer_name=rep.loan.customer.full_name if rep.loan and rep.loan.customer else None,
        amount_paid=rep.amount_paid,
        principal_paid=rep.principal_paid,
        interest_paid=rep.interest_paid,
        payment_date=rep.payment_date,
        payment_method=rep.payment_method,
        notes=rep.notes,
        recorded_by_id=rep.recorded_by_id,
    )


@router.get("", response_model=List[RepaymentOut])
def list_repayments(
    loan_id: Optional[int] = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    q = db.query(Repayment)
    if current_user.role == "customer":
        q = q.filter(Repayment.customer_id == current_user.id)
    if loan_id is not None:
        q = q.filter(Repayment.loan_id == loan_id)

    reps = q.order_by(Repayment.payment_date.desc()).all()
    return [_serialize_repayment(r) for r in reps]


@router.post("", response_model=RepaymentOut, status_code=status.HTTP_201_CREATED)
def create_repayment(
    payload: RepaymentCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    loan = db.query(Loan).filter(Loan.id == payload.loan_id).first()
    if not loan:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Loan not found.")
    if current_user.role == "customer" and loan.customer_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only record simulated repayments for your own loans.",
        )

    repayment = record_repayment(
        db,
        loan=loan,
        amount_paid=payload.amount_paid,
        recorded_by=current_user,
        schedule_id=payload.schedule_id,
        payment_method=payload.payment_method,
        notes=payload.notes,
    )
    log_audit_event(
        db,
        actor_id=current_user.id,
        action="repayment_recorded",
        entity_type="repayment",
        entity_id=repayment.id,
        details={"loan_id": loan.id, "amount_paid": float(repayment.amount_paid)},
    )
    db.commit()
    db.refresh(repayment)
    return _serialize_repayment(repayment)


@router.get("/{repayment_id}", response_model=RepaymentOut)
def get_repayment(
    repayment_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rep = db.query(Repayment).filter(Repayment.id == repayment_id).first()
    if not rep:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Repayment record not found.")
    if current_user.role == "customer" and rep.customer_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied.")
    return _serialize_repayment(rep)

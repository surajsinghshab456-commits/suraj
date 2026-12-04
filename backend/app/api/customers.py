from __future__ import annotations

from decimal import Decimal
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.api.deps import require_roles
from app.core.database import get_db
from app.models import Loan, LoanApplication, RepaymentSchedule, User
from app.schemas.schemas import CustomerSummaryOut, UserOut
from app.services.loan_service import refresh_overdue_statuses


router = APIRouter(prefix="/customers", tags=["Customer Management"])


def _build_customer_summary(db: Session, user: User) -> CustomerSummaryOut:
    apps = db.query(LoanApplication).filter(LoanApplication.customer_id == user.id).all()
    loans = db.query(Loan).filter(Loan.customer_id == user.id).all()
    loan_ids = [l.id for l in loans]
    overdue_cnt = (
        db.query(RepaymentSchedule)
        .filter(RepaymentSchedule.loan_id.in_(loan_ids), RepaymentSchedule.status == "overdue")
        .count()
        if loan_ids
        else 0
    )

    total_borrowed = sum((Decimal(l.principal_amount) for l in loans), Decimal("0.00"))
    total_outstanding = sum((Decimal(l.outstanding_principal) for l in loans), Decimal("0.00"))

    return CustomerSummaryOut(
        user=UserOut.model_validate(user),
        total_applications=len(apps),
        approved_applications=sum(1 for a in apps if a.status in ("approved", "disbursed", "closed")),
        active_loans_count=sum(1 for l in loans if l.status == "active"),
        total_borrowed=total_borrowed,
        total_outstanding=total_outstanding,
        overdue_installments=overdue_cnt,
    )


@router.get("", response_model=List[CustomerSummaryOut])
def list_customers(
    search: Optional[str] = Query(default=None),
    employment_type: Optional[str] = Query(default=None),
    min_credit_score: Optional[int] = Query(default=None, ge=300, le=900),
    current_user: User = Depends(require_roles("admin", "loan_officer")),
    db: Session = Depends(get_db),
):
    refresh_overdue_statuses(db)
    db.commit()

    q = db.query(User).filter(User.role == "customer")
    if search:
        pat = f"%{search.strip()}%"
        q = q.filter((User.full_name.ilike(pat)) | (User.email.ilike(pat)))

    customers = q.order_by(User.created_at.desc()).all()
    results: List[CustomerSummaryOut] = []
    for cust in customers:
        prof = cust.customer_profile
        if employment_type and (not prof or prof.employment_type != employment_type):
            continue
        if min_credit_score is not None and (not prof or prof.credit_score < min_credit_score):
            continue
        results.append(_build_customer_summary(db, cust))
    return results


@router.get("/{customer_id}")
def get_customer_detail(
    customer_id: int,
    current_user: User = Depends(require_roles("admin", "loan_officer")),
    db: Session = Depends(get_db),
):
    cust = db.query(User).filter(User.id == customer_id, User.role == "customer").first()
    if not cust:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Customer not found.")

    refresh_overdue_statuses(db)
    db.commit()

    summary = _build_customer_summary(db, cust)
    apps = (
        db.query(LoanApplication)
        .filter(LoanApplication.customer_id == cust.id)
        .order_by(LoanApplication.created_at.desc())
        .all()
    )
    loans = (
        db.query(Loan)
        .filter(Loan.customer_id == cust.id)
        .order_by(Loan.disbursed_at.desc())
        .all()
    )

    return {
        "summary": summary,
        "applications": [
            {
                "id": a.id,
                "application_number": a.application_number,
                "loan_type": a.loan_type,
                "requested_amount": float(a.requested_amount),
                "requested_tenure_months": a.requested_tenure_months,
                "interest_rate": float(a.interest_rate),
                "status": a.status,
                "credit_score": a.credit_score,
                "created_at": a.created_at,
            }
            for a in apps
        ],
        "loans": [
            {
                "id": l.id,
                "loan_number": l.loan_number,
                "principal_amount": float(l.principal_amount),
                "outstanding_principal": float(l.outstanding_principal),
                "monthly_emi": float(l.monthly_emi),
                "status": l.status,
                "next_due_date": l.next_due_date,
                "disbursed_at": l.disbursed_at,
            }
            for l in loans
        ],
    }

from __future__ import annotations

from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_roles
from app.core.database import get_db
from app.ml.risk_engine import risk_engine
from app.models import CreditRiskAssessment, LoanApplication, User
from app.schemas.schemas import CreditRiskAssessRequest, CreditRiskAssessmentOut
from app.services.audit_service import log_audit_event


router = APIRouter(prefix="/credit-risk", tags=["AI Credit Risk"])


@router.get("/model-info")
def get_model_info(current_user: User = Depends(get_current_user)):
    return risk_engine.get_metadata()


@router.post("/assess", response_model=CreditRiskAssessmentOut)
def assess_credit_risk(
    payload: CreditRiskAssessRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    app_obj: LoanApplication | None = None
    if payload.application_id is not None:
        app_obj = db.query(LoanApplication).filter(LoanApplication.id == payload.application_id).first()
        if not app_obj:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Loan application not found.")
        if current_user.role == "customer" and app_obj.customer_id != current_user.id:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied.")

        result = risk_engine.assess(
            monthly_income=payload.monthly_income or app_obj.monthly_income,
            monthly_expenses=payload.monthly_expenses if payload.monthly_expenses is not None else app_obj.monthly_expenses,
            existing_emi=payload.existing_emi if payload.existing_emi is not None else app_obj.existing_monthly_emi,
            credit_score=payload.credit_score or app_obj.credit_score,
            requested_loan_amount=payload.requested_loan_amount or app_obj.requested_amount,
            loan_tenure=payload.loan_tenure or app_obj.requested_tenure_months,
            employment_duration=payload.employment_duration if payload.employment_duration is not None else app_obj.employment_duration_months,
            employment_type=payload.employment_type or app_obj.employment_type,
            application_id=app_obj.id,
        )

        # Persist assessment for staff-triggered or application-linked runs
        record = CreditRiskAssessment(
            application_id=app_obj.id,
            assessed_by_id=current_user.id,
            default_probability=result.default_probability,
            risk_category=result.risk_category,
            debt_to_income_ratio=result.debt_to_income_ratio,
            loan_to_income_ratio=result.loan_to_income_ratio,
            model_name=result.model_name,
            contributing_factors=[f.model_dump() for f in result.contributing_factors],
            risk_explanation=result.risk_explanation,
            suggested_actions=result.suggested_actions,
        )
        db.add(record)
        log_audit_event(
            db,
            actor_id=current_user.id,
            action="credit_risk_assessed",
            entity_type="loan_application",
            entity_id=app_obj.id,
            details={"probability": result.default_probability, "category": result.risk_category},
        )
        db.commit()
        db.refresh(record)
        return CreditRiskAssessmentOut.model_validate(record)

    required_fields = [
        payload.monthly_income,
        payload.monthly_expenses,
        payload.credit_score,
        payload.requested_loan_amount,
        payload.loan_tenure,
        payload.employment_duration,
        payload.employment_type,
    ]
    if any(v is None for v in required_fields):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Provide either application_id or all borrower financial fields.",
        )

    return risk_engine.assess(
        monthly_income=payload.monthly_income,  # type: ignore[arg-type]
        monthly_expenses=payload.monthly_expenses,  # type: ignore[arg-type]
        existing_emi=payload.existing_emi or 0,
        credit_score=payload.credit_score,  # type: ignore[arg-type]
        requested_loan_amount=payload.requested_loan_amount,  # type: ignore[arg-type]
        loan_tenure=payload.loan_tenure,  # type: ignore[arg-type]
        employment_duration=payload.employment_duration,  # type: ignore[arg-type]
        employment_type=payload.employment_type,  # type: ignore[arg-type]
    )


@router.get("/portfolio/summary")
def get_portfolio_risk_summary(
    current_user: User = Depends(require_roles("admin", "loan_officer")),
    db: Session = Depends(get_db),
):
    assessments = (
        db.query(CreditRiskAssessment)
        .order_by(CreditRiskAssessment.created_at.desc())
        .all()
    )
    latest_by_app = {}
    for ra in assessments:
        if ra.application_id not in latest_by_app:
            latest_by_app[ra.application_id] = ra

    items = list(latest_by_app.values())
    counts = {"low": 0, "medium": 0, "high": 0}
    avg_prob = 0.0
    if items:
        for item in items:
            if item.risk_category in counts:
                counts[item.risk_category] += 1
        avg_prob = round(sum(i.default_probability for i in items) / len(items), 4)

    high_risk_apps = []
    for item in sorted(items, key=lambda x: x.default_probability, reverse=True)[:10]:
        if item.application:
            high_risk_apps.append(
                {
                    "application_id": item.application_id,
                    "application_number": item.application.application_number,
                    "applicant_name": item.application.applicant_name,
                    "loan_type": item.application.loan_type,
                    "requested_amount": float(item.application.requested_amount),
                    "default_probability": item.default_probability,
                    "risk_category": item.risk_category,
                    "status": item.application.status,
                }
            )

    return {
        "total_assessed": len(items),
        "average_default_probability": avg_prob,
        "counts": counts,
        "top_risk_applications": high_risk_apps,
        "model_metadata": risk_engine.get_metadata(),
    }


@router.get("/{application_id}", response_model=List[CreditRiskAssessmentOut])
def get_application_risk_history(
    application_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    app = db.query(LoanApplication).filter(LoanApplication.id == application_id).first()
    if not app:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Loan application not found.")
    if current_user.role == "customer" and app.customer_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied.")

    assessments = (
        db.query(CreditRiskAssessment)
        .filter(CreditRiskAssessment.application_id == application_id)
        .order_by(CreditRiskAssessment.created_at.desc())
        .all()
    )
    return [CreditRiskAssessmentOut.model_validate(a) for a in assessments]

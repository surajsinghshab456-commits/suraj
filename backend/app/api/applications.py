from __future__ import annotations

import math
from datetime import datetime, timezone
from decimal import Decimal
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_roles
from app.core.database import get_db
from app.ml.risk_engine import risk_engine
from app.models import (
    ApplicationNote,
    CreditRiskAssessment,
    LoanApplication,
    LoanProduct,
    User,
)
from app.schemas.schemas import (
    ApplicationNoteCreate,
    ApplicationNoteOut,
    ApplicationStatusUpdate,
    CreditRiskAssessmentOut,
    LoanApplicationCreate,
    LoanApplicationOut,
    LoanApplicationUpdate,
    PaginatedApplicationsResponse,
)
from app.services.audit_service import log_audit_event
from app.services.loan_service import disburse_loan_from_application, generate_code
from app.services.notification_service import create_notification, notify_roles


router = APIRouter(prefix="/applications", tags=["Loan Applications"])


def _serialize_application(app: LoanApplication) -> LoanApplicationOut:
    latest_risk = app.risk_assessments[0] if app.risk_assessments else None
    risk_out = CreditRiskAssessmentOut.model_validate(latest_risk) if latest_risk else None
    return LoanApplicationOut(
        id=app.id,
        application_number=app.application_number,
        customer_id=app.customer_id,
        loan_product_id=app.loan_product_id,
        loan_product_name=app.loan_product.name if app.loan_product else None,
        assigned_officer_id=app.assigned_officer_id,
        assigned_officer_name=app.assigned_officer.full_name if app.assigned_officer else None,
        loan_type=app.loan_type,
        status=app.status,
        status_history=app.status_history or [],
        applicant_name=app.applicant_name,
        applicant_email=app.applicant_email,
        applicant_phone=app.applicant_phone,
        age=app.age,
        employment_type=app.employment_type,
        residential_status=app.residential_status,
        monthly_income=app.monthly_income,
        monthly_expenses=app.monthly_expenses,
        existing_monthly_emi=app.existing_monthly_emi,
        employment_duration_months=app.employment_duration_months,
        credit_score=app.credit_score,
        requested_amount=app.requested_amount,
        requested_tenure_months=app.requested_tenure_months,
        interest_rate=app.interest_rate,
        purpose=app.purpose,
        latest_risk=risk_out,
        created_at=app.created_at,
        updated_at=app.updated_at,
    )


def _check_application_access(app: LoanApplication, user: User) -> None:
    if user.role == "admin":
        return
    if user.role == "loan_officer":
        if app.assigned_officer_id is None or app.assigned_officer_id == user.id:
            return
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="This application is assigned to another loan officer.",
        )
    if app.customer_id != user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to access this loan application.",
        )


@router.get("", response_model=PaginatedApplicationsResponse)
def list_applications(
    search: Optional[str] = Query(default=None),
    status_filter: Optional[str] = Query(default=None, alias="status"),
    loan_type: Optional[str] = Query(default=None),
    assigned_to_me: bool = Query(default=False),
    sort_by: str = Query(default="created_at"),
    sort_order: str = Query(default="desc"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=12, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    q = db.query(LoanApplication)

    if current_user.role == "customer":
        q = q.filter(LoanApplication.customer_id == current_user.id)
    elif current_user.role == "loan_officer":
        if assigned_to_me:
            q = q.filter(LoanApplication.assigned_officer_id == current_user.id)
        else:
            q = q.filter(
                (LoanApplication.assigned_officer_id == current_user.id)
                | (LoanApplication.assigned_officer_id.is_(None))
            )

    if status_filter:
        q = q.filter(LoanApplication.status == status_filter)
    if loan_type:
        q = q.filter(LoanApplication.loan_type == loan_type)
    if search:
        pat = f"%{search.strip()}%"
        q = q.filter(
            (LoanApplication.application_number.ilike(pat))
            | (LoanApplication.applicant_name.ilike(pat))
            | (LoanApplication.applicant_email.ilike(pat))
        )

    sort_col_map = {
        "created_at": LoanApplication.created_at,
        "requested_amount": LoanApplication.requested_amount,
        "credit_score": LoanApplication.credit_score,
        "status": LoanApplication.status,
    }
    sort_col = sort_col_map.get(sort_by, LoanApplication.created_at)
    q = q.order_by(sort_col.asc() if sort_order == "asc" else sort_col.desc())

    total = q.count()
    total_pages = max(1, math.ceil(total / page_size))
    apps = q.offset((page - 1) * page_size).limit(page_size).all()

    return PaginatedApplicationsResponse(
        items=[_serialize_application(a) for a in apps],
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
    )


@router.post("", response_model=LoanApplicationOut, status_code=status.HTTP_201_CREATED)
def create_application(
    payload: LoanApplicationCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    product = db.query(LoanProduct).filter(LoanProduct.id == payload.loan_product_id).first()
    if not product or not product.is_active:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Selected loan product is unavailable or inactive.",
        )

    if not (product.min_amount <= payload.requested_amount <= product.max_amount):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Requested amount must be between ${product.min_amount:,.2f} and ${product.max_amount:,.2f} for {product.name}.",
        )
    if not (product.min_tenure_months <= payload.requested_tenure_months <= product.max_tenure_months):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Tenure must be between {product.min_tenure_months} and {product.max_tenure_months} months for {product.name}.",
        )

    rate = payload.interest_rate if payload.interest_rate is not None else product.min_interest_rate
    if not (product.min_interest_rate <= rate <= product.max_interest_rate):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Interest rate must be between {product.min_interest_rate}% and {product.max_interest_rate}% for {product.name}.",
        )

    now_iso = datetime.now(timezone.utc).isoformat()
    # Assign to an active loan officer round-robin if available
    officers = (
        db.query(User)
        .filter(User.role == "loan_officer", User.is_active.is_(True))
        .order_by(User.id.asc())
        .all()
    )
    assigned_officer_id = None
    if officers:
        existing_count = db.query(LoanApplication).count()
        assigned_officer_id = officers[existing_count % len(officers)].id

    app = LoanApplication(
        application_number=generate_code("LW"),
        customer_id=current_user.id,
        loan_product_id=product.id,
        assigned_officer_id=assigned_officer_id,
        loan_type=product.loan_type,
        status="submitted",
        status_history=[
            {
                "status": "submitted",
                "timestamp": now_iso,
                "changed_by": current_user.full_name,
                "note": "Loan application submitted.",
            }
        ],
        applicant_name=payload.applicant_name.strip(),
        applicant_email=payload.applicant_email.lower(),
        applicant_phone=payload.applicant_phone.strip(),
        age=payload.age,
        employment_type=payload.employment_type,
        residential_status=payload.residential_status,
        monthly_income=payload.monthly_income,
        monthly_expenses=payload.monthly_expenses,
        existing_monthly_emi=payload.existing_monthly_emi,
        employment_duration_months=payload.employment_duration_months,
        credit_score=payload.credit_score,
        requested_amount=payload.requested_amount,
        requested_tenure_months=payload.requested_tenure_months,
        interest_rate=rate,
        purpose=payload.purpose.strip(),
    )
    db.add(app)
    db.flush()

    # Run ML Credit Risk Assessment automatically (decision-support only, never auto-decides)
    risk_out = risk_engine.assess(
        monthly_income=app.monthly_income,
        monthly_expenses=app.monthly_expenses,
        existing_emi=app.existing_monthly_emi,
        credit_score=app.credit_score,
        requested_loan_amount=app.requested_amount,
        loan_tenure=app.requested_tenure_months,
        employment_duration=app.employment_duration_months,
        employment_type=app.employment_type,
        application_id=app.id,
    )
    ra = CreditRiskAssessment(
        application_id=app.id,
        assessed_by_id=current_user.id,
        default_probability=risk_out.default_probability,
        risk_category=risk_out.risk_category,
        debt_to_income_ratio=risk_out.debt_to_income_ratio,
        loan_to_income_ratio=risk_out.loan_to_income_ratio,
        model_name=risk_out.model_name,
        contributing_factors=[f.model_dump() for f in risk_out.contributing_factors],
        risk_explanation=risk_out.risk_explanation,
        suggested_actions=risk_out.suggested_actions,
    )
    db.add(ra)

    notify_roles(
        db,
        roles=["admin"],
        title=f"New Application Submitted ({app.application_number})",
        message=f"{app.applicant_name} requested ${float(app.requested_amount):,.2f} ({app.loan_type.title()} Loan). Indicative AI Risk: {risk_out.risk_category.upper()}.",
        category="application",
        link_url=f"/applications/{app.id}",
    )
    if assigned_officer_id:
        create_notification(
            db,
            user_id=assigned_officer_id,
            title=f"Assigned Application ({app.application_number})",
            message=f"You have been assigned {app.applicant_name}'s {app.loan_type.title()} Loan application for manual review.",
            category="application",
            link_url=f"/applications/{app.id}",
        )

    log_audit_event(
        db,
        actor_id=current_user.id,
        action="application_submitted",
        entity_type="loan_application",
        entity_id=app.id,
        details={"application_number": app.application_number, "amount": float(app.requested_amount)},
    )
    db.commit()
    db.refresh(app)
    return _serialize_application(app)


@router.get("/{application_id}", response_model=LoanApplicationOut)
def get_application(
    application_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    app = db.query(LoanApplication).filter(LoanApplication.id == application_id).first()
    if not app:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Loan application not found.")
    _check_application_access(app, current_user)
    return _serialize_application(app)


@router.put("/{application_id}", response_model=LoanApplicationOut)
def update_application(
    application_id: int,
    payload: LoanApplicationUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    app = db.query(LoanApplication).filter(LoanApplication.id == application_id).first()
    if not app:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Loan application not found.")
    _check_application_access(app, current_user)

    if current_user.role == "customer" and app.status not in ("submitted", "documents_required"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Applications can only be edited by the applicant while Submitted or Documents Required.",
        )

    data = payload.model_dump(exclude_unset=True)
    if current_user.role != "admin" and "assigned_officer_id" in data:
        data.pop("assigned_officer_id")

    for k, v in data.items():
        setattr(app, k, v)

    log_audit_event(
        db,
        actor_id=current_user.id,
        action="application_updated",
        entity_type="loan_application",
        entity_id=app.id,
        details={"updated_fields": list(data.keys())},
    )
    db.commit()
    db.refresh(app)
    return _serialize_application(app)


@router.patch("/{application_id}/status", response_model=LoanApplicationOut)
def update_application_status(
    application_id: int,
    payload: ApplicationStatusUpdate,
    current_user: User = Depends(require_roles("admin", "loan_officer")),
    db: Session = Depends(get_db),
):
    app = db.query(LoanApplication).filter(LoanApplication.id == application_id).first()
    if not app:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Loan application not found.")
    _check_application_access(app, current_user)

    # Loan officers can move into review/documents_required, or recommend via notes; admins can also approve/reject/disburse
    if current_user.role == "loan_officer" and payload.status in ("disbursed", "closed"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only administrators can disburse or close loans.",
        )

    old_status = app.status
    app.status = payload.status
    if payload.assigned_officer_id is not None and current_user.role == "admin":
        app.assigned_officer_id = payload.assigned_officer_id

    history = list(app.status_history or [])
    history.append(
        {
            "status": payload.status,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "changed_by": current_user.full_name,
            "note": payload.note or f"Status updated from {old_status} to {payload.status}.",
        }
    )
    app.status_history = history

    if payload.status == "disbursed" and app.loan is None:
        disburse_loan_from_application(db, app)

    # Notify customer on status transitions
    notif_title = f"Application {app.application_number}: {payload.status.replace('_', ' ').title()}"
    if payload.status == "documents_required":
        notif_title = f"Additional Documents Requested ({app.application_number})"
    elif payload.status == "approved":
        notif_title = f"Loan Application Approved ({app.application_number})"
    elif payload.status == "rejected":
        notif_title = f"Loan Application Decision ({app.application_number})"

    create_notification(
        db,
        user_id=app.customer_id,
        title=notif_title,
        message=payload.note or f"Your application status is now {payload.status.replace('_', ' ').title()}.",
        category="status",
        link_url=f"/applications/{app.id}",
    )

    log_audit_event(
        db,
        actor_id=current_user.id,
        action="application_status_changed",
        entity_type="loan_application",
        entity_id=app.id,
        details={"from": old_status, "to": payload.status, "note": payload.note},
    )
    db.commit()
    db.refresh(app)
    return _serialize_application(app)


@router.get("/{application_id}/notes", response_model=List[ApplicationNoteOut])
def list_application_notes(
    application_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    app = db.query(LoanApplication).filter(LoanApplication.id == application_id).first()
    if not app:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Loan application not found.")
    _check_application_access(app, current_user)

    q = db.query(ApplicationNote).filter(ApplicationNote.application_id == application_id)
    if current_user.role == "customer":
        q = q.filter(ApplicationNote.is_internal.is_(False))
    notes = q.order_by(ApplicationNote.created_at.desc()).all()

    return [
        ApplicationNoteOut(
            id=n.id,
            application_id=n.application_id,
            author_id=n.author_id,
            author_name=n.author.full_name if n.author else None,
            author_role=n.author.role if n.author else None,
            note=n.note,
            recommendation=n.recommendation,
            is_internal=n.is_internal,
            created_at=n.created_at,
        )
        for n in notes
    ]


@router.post("/{application_id}/notes", response_model=ApplicationNoteOut, status_code=status.HTTP_201_CREATED)
def add_application_note(
    application_id: int,
    payload: ApplicationNoteCreate,
    current_user: User = Depends(require_roles("admin", "loan_officer")),
    db: Session = Depends(get_db),
):
    app = db.query(LoanApplication).filter(LoanApplication.id == application_id).first()
    if not app:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Loan application not found.")
    _check_application_access(app, current_user)

    note = ApplicationNote(
        application_id=app.id,
        author_id=current_user.id,
        note=payload.note.strip(),
        recommendation=payload.recommendation,
        is_internal=payload.is_internal,
    )
    db.add(note)
    log_audit_event(
        db,
        actor_id=current_user.id,
        action="application_note_added",
        entity_type="loan_application",
        entity_id=app.id,
        details={"recommendation": payload.recommendation, "is_internal": payload.is_internal},
    )
    db.commit()
    db.refresh(note)

    return ApplicationNoteOut(
        id=note.id,
        application_id=note.application_id,
        author_id=note.author_id,
        author_name=current_user.full_name,
        author_role=current_user.role,
        note=note.note,
        recommendation=note.recommendation,
        is_internal=note.is_internal,
        created_at=note.created_at,
    )

from __future__ import annotations

from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_roles
from app.core.database import get_db
from app.models import LoanApplication, LoanProduct, User
from app.schemas.schemas import LoanProductCreate, LoanProductOut, LoanProductUpdate
from app.services.audit_service import log_audit_event


router = APIRouter(prefix="/loan-products", tags=["Loan Products"])


@router.get("", response_model=List[LoanProductOut])
def list_loan_products(
    active_only: bool = Query(default=False),
    loan_type: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
):
    q = db.query(LoanProduct)
    if active_only:
        q = q.filter(LoanProduct.is_active.is_(True))
    if loan_type:
        q = q.filter(LoanProduct.loan_type == loan_type)
    return [LoanProductOut.model_validate(p) for p in q.order_by(LoanProduct.id.asc()).all()]


@router.post("", response_model=LoanProductOut, status_code=status.HTTP_201_CREATED)
def create_loan_product(
    payload: LoanProductCreate,
    current_user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    existing = db.query(LoanProduct).filter(LoanProduct.name == payload.name.strip()).first()
    if existing:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="A loan product with this name already exists.")

    product = LoanProduct(**payload.model_dump())
    db.add(product)
    db.flush()

    log_audit_event(
        db,
        actor_id=current_user.id,
        action="loan_product_created",
        entity_type="loan_product",
        entity_id=product.id,
        details={"name": product.name, "loan_type": product.loan_type},
    )
    db.commit()
    db.refresh(product)
    return LoanProductOut.model_validate(product)


@router.put("/{product_id}", response_model=LoanProductOut)
def update_loan_product(
    product_id: int,
    payload: LoanProductUpdate,
    current_user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    product = db.query(LoanProduct).filter(LoanProduct.id == product_id).first()
    if not product:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Loan product not found.")

    data = payload.model_dump(exclude_unset=True)
    for k, v in data.items():
        setattr(product, k, v)

    if product.max_amount < product.min_amount:
        raise HTTPException(status_code=400, detail="max_amount must be >= min_amount")
    if product.max_interest_rate < product.min_interest_rate:
        raise HTTPException(status_code=400, detail="max_interest_rate must be >= min_interest_rate")
    if product.max_tenure_months < product.min_tenure_months:
        raise HTTPException(status_code=400, detail="max_tenure_months must be >= min_tenure_months")

    log_audit_event(
        db,
        actor_id=current_user.id,
        action="loan_product_updated",
        entity_type="loan_product",
        entity_id=product.id,
        details={"updated": list(data.keys())},
    )
    db.commit()
    db.refresh(product)
    return LoanProductOut.model_validate(product)


@router.delete("/{product_id}", status_code=status.HTTP_200_OK)
def delete_loan_product(
    product_id: int,
    current_user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    product = db.query(LoanProduct).filter(LoanProduct.id == product_id).first()
    if not product:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Loan product not found.")

    linked = db.query(LoanApplication).filter(LoanApplication.loan_product_id == product_id).count()
    if linked > 0:
        # Preserve referential integrity: deactivate instead of hard-deleting products with historical applications
        product.is_active = False
        action = "loan_product_deactivated"
        msg = "Product has linked applications and was deactivated."
    else:
        db.delete(product)
        action = "loan_product_deleted"
        msg = "Loan product deleted."

    log_audit_event(
        db,
        actor_id=current_user.id,
        action=action,
        entity_type="loan_product",
        entity_id=product_id,
    )
    db.commit()
    return {"message": msg}

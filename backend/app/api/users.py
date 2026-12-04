from __future__ import annotations

from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.api.deps import require_roles
from app.core.database import get_db
from app.core.security import hash_password
from app.models import AuditLog, CustomerProfile, User
from app.schemas.schemas import AdminUserCreate, AdminUserUpdate, UserOut
from app.services.audit_service import log_audit_event


router = APIRouter(prefix="/users", tags=["User Management"])


@router.get("", response_model=List[UserOut])
def list_users(
    role: Optional[str] = Query(default=None),
    search: Optional[str] = Query(default=None),
    current_user: User = Depends(require_roles("admin", "loan_officer")),
    db: Session = Depends(get_db),
):
    q = db.query(User)
    if current_user.role == "loan_officer":
        # Loan officers can view customer accounts or officer directory, not arbitrary admin edits
        q = q.filter(User.role.in_(["customer", "loan_officer"]))
    if role:
        q = q.filter(User.role == role)
    if search:
        pattern = f"%{search.strip()}%"
        q = q.filter((User.full_name.ilike(pattern)) | (User.email.ilike(pattern)))
    users = q.order_by(User.created_at.desc()).all()
    return [UserOut.model_validate(u) for u in users]


@router.post("", response_model=UserOut, status_code=status.HTTP_201_CREATED)
def create_user(
    payload: AdminUserCreate,
    current_user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    existing = db.query(User).filter(User.email == payload.email.lower()).first()
    if existing:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Email already registered.")

    user = User(
        email=payload.email.lower(),
        full_name=payload.full_name.strip(),
        password_hash=hash_password(payload.password),
        role=payload.role,
        phone=payload.phone,
        is_active=True,
    )
    db.add(user)
    db.flush()

    if user.role == "customer":
        db.add(CustomerProfile(user_id=user.id, phone=payload.phone))

    log_audit_event(
        db,
        actor_id=current_user.id,
        action="admin_created_user",
        entity_type="user",
        entity_id=user.id,
        details={"role": user.role, "email": user.email},
    )
    db.commit()
    db.refresh(user)
    return UserOut.model_validate(user)


@router.put("/{user_id}", response_model=UserOut)
def update_user(
    user_id: int,
    payload: AdminUserUpdate,
    current_user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.")

    if user.id == current_user.id and payload.is_active is False:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Cannot deactivate your own account.")

    if payload.full_name is not None:
        user.full_name = payload.full_name.strip()
    if payload.role is not None:
        user.role = payload.role
    if payload.is_active is not None:
        user.is_active = payload.is_active
    if payload.phone is not None:
        user.phone = payload.phone

    log_audit_event(
        db,
        actor_id=current_user.id,
        action="admin_updated_user",
        entity_type="user",
        entity_id=user.id,
        details={k: v for k, v in payload.model_dump().items() if v is not None},
    )
    db.commit()
    db.refresh(user)
    return UserOut.model_validate(user)


@router.get("/audit-logs", tags=["Audit Logs"])
def get_audit_logs(
    limit: int = Query(default=50, ge=1, le=200),
    current_user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    logs = db.query(AuditLog).order_by(AuditLog.created_at.desc()).limit(limit).all()
    return [
        {
            "id": l.id,
            "actor_id": l.actor_id,
            "actor_name": l.actor.full_name if l.actor else "System",
            "action": l.action,
            "entity_type": l.entity_type,
            "entity_id": l.entity_id,
            "details": l.details,
            "ip_address": l.ip_address,
            "created_at": l.created_at,
        }
        for l in logs
    ]

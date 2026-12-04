from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.api.deps import get_client_ip, get_current_user
from app.core.database import get_db
from app.core.security import auth_rate_limiter, create_access_token, hash_password, verify_password
from app.models import CustomerProfile, User
from app.schemas.schemas import (
    ChangePasswordRequest,
    LoginRequest,
    RegisterRequest,
    TokenResponse,
    UserOut,
    UserProfileUpdate,
)
from app.services.audit_service import log_audit_event
from app.services.notification_service import create_notification


router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
def register(payload: RegisterRequest, request: Request, db: Session = Depends(get_db)):
    ip = get_client_ip(request)
    auth_rate_limiter.check(f"register:{ip}")

    existing = db.query(User).filter(User.email == payload.email.lower()).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
        )

    user = User(
        email=payload.email.lower(),
        full_name=payload.full_name.strip(),
        password_hash=hash_password(payload.password),
        role="customer",
        phone=payload.phone,
        is_active=True,
    )
    db.add(user)
    db.flush()

    profile = CustomerProfile(user_id=user.id, phone=payload.phone)
    db.add(profile)

    create_notification(
        db,
        user_id=user.id,
        title="Welcome to LoanWise AI",
        message="Your educational FinTech account is ready. Explore the EMI Calculator, Eligibility Analyzer, or submit a synthetic loan application.",
        category="system",
        link_url="/dashboard",
    )
    log_audit_event(
        db,
        actor_id=user.id,
        action="user_registered",
        entity_type="user",
        entity_id=user.id,
        details={"role": user.role},
        ip_address=ip,
    )
    db.commit()
    db.refresh(user)

    token = create_access_token(user.id, user.role)
    return TokenResponse(access_token=token, user=UserOut.model_validate(user))


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, request: Request, db: Session = Depends(get_db)):
    ip = get_client_ip(request)
    auth_rate_limiter.check(f"login:{ip}")

    user = db.query(User).filter(User.email == payload.email.lower()).first()
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Your account is currently disabled. Please contact an administrator.",
        )

    log_audit_event(
        db,
        actor_id=user.id,
        action="user_login",
        entity_type="user",
        entity_id=user.id,
        details={"role": user.role},
        ip_address=ip,
    )
    db.commit()

    token = create_access_token(user.id, user.role)
    return TokenResponse(access_token=token, user=UserOut.model_validate(user))


@router.get("/me", response_model=UserOut)
def get_me(current_user: User = Depends(get_current_user)):
    return UserOut.model_validate(current_user)


@router.put("/profile", response_model=UserOut)
def update_profile(
    payload: UserProfileUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if payload.full_name is not None:
        current_user.full_name = payload.full_name.strip()
    if payload.phone is not None:
        current_user.phone = payload.phone

    profile = current_user.customer_profile
    if profile is None and current_user.role == "customer":
        profile = CustomerProfile(user_id=current_user.id)
        db.add(profile)
        db.flush()

    if profile is not None:
        profile_fields = [
            "age",
            "phone",
            "residential_status",
            "employment_type",
            "employment_duration_months",
            "monthly_income",
            "monthly_expenses",
            "existing_monthly_emi",
            "credit_score",
            "address",
        ]
        for field in profile_fields:
            val = getattr(payload, field)
            if val is not None:
                setattr(profile, field, val)

    log_audit_event(
        db,
        actor_id=current_user.id,
        action="profile_updated",
        entity_type="user",
        entity_id=current_user.id,
        details={"updated_fields": [k for k, v in payload.model_dump().items() if v is not None]},
    )
    db.commit()
    db.refresh(current_user)
    return UserOut.model_validate(current_user)


@router.post("/change-password", status_code=status.HTTP_200_OK)
def change_password(
    payload: ChangePasswordRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not verify_password(payload.current_password, current_user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Current password is incorrect.",
        )

    current_user.password_hash = hash_password(payload.new_password)
    log_audit_event(
        db,
        actor_id=current_user.id,
        action="password_changed",
        entity_type="user",
        entity_id=current_user.id,
    )
    db.commit()
    return {"message": "Password updated successfully."}

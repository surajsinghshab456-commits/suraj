from __future__ import annotations

from datetime import date, datetime, timezone
from decimal import Decimal
from typing import Any, List, Optional

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    JSON,
    Numeric,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False, index=True)
    full_name: Mapped[str] = mapped_column(String(150), nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
        default="customer",
        index=True,
    )
    phone: Mapped[Optional[str]] = mapped_column(String(30), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow
    )

    __table_args__ = (
        CheckConstraint("role IN ('admin', 'loan_officer', 'customer')", name="ck_users_role"),
    )

    customer_profile: Mapped[Optional["CustomerProfile"]] = relationship(
        back_populates="user", uselist=False, cascade="all, delete-orphan"
    )
    applications: Mapped[List["LoanApplication"]] = relationship(
        back_populates="customer",
        foreign_keys="LoanApplication.customer_id",
    )
    assigned_applications: Mapped[List["LoanApplication"]] = relationship(
        back_populates="assigned_officer",
        foreign_keys="LoanApplication.assigned_officer_id",
    )
    loans: Mapped[List["Loan"]] = relationship(back_populates="customer")
    notifications: Mapped[List["Notification"]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )


class CustomerProfile(Base):
    __tablename__ = "customer_profiles"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False, index=True
    )
    age: Mapped[int] = mapped_column(Integer, nullable=False, default=30)
    phone: Mapped[Optional[str]] = mapped_column(String(30), nullable=True)
    residential_status: Mapped[str] = mapped_column(String(40), nullable=False, default="rented")
    employment_type: Mapped[str] = mapped_column(String(40), nullable=False, default="salaried")
    employment_duration_months: Mapped[int] = mapped_column(Integer, nullable=False, default=24)
    monthly_income: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False, default=Decimal("5000.00"))
    monthly_expenses: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False, default=Decimal("2000.00"))
    existing_monthly_emi: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False, default=Decimal("0.00"))
    credit_score: Mapped[int] = mapped_column(Integer, nullable=False, default=680)
    address: Mapped[Optional[str]] = mapped_column(String(300), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow
    )

    __table_args__ = (
        CheckConstraint("age >= 18 AND age <= 100", name="ck_customer_age"),
        CheckConstraint("credit_score >= 300 AND credit_score <= 900", name="ck_customer_credit_score"),
        CheckConstraint("monthly_income >= 0", name="ck_customer_income"),
        CheckConstraint("monthly_expenses >= 0", name="ck_customer_expenses"),
        CheckConstraint("existing_monthly_emi >= 0", name="ck_customer_emi"),
    )

    user: Mapped["User"] = relationship(back_populates="customer_profile")


class LoanProduct(Base):
    __tablename__ = "loan_products"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(120), unique=True, nullable=False)
    loan_type: Mapped[str] = mapped_column(String(40), nullable=False, index=True)
    min_amount: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    max_amount: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    min_interest_rate: Mapped[Decimal] = mapped_column(Numeric(5, 2), nullable=False)
    max_interest_rate: Mapped[Decimal] = mapped_column(Numeric(5, 2), nullable=False)
    min_tenure_months: Mapped[int] = mapped_column(Integer, nullable=False)
    max_tenure_months: Mapped[int] = mapped_column(Integer, nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False, default="")
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow
    )

    __table_args__ = (
        CheckConstraint(
            "loan_type IN ('personal', 'home', 'education', 'business', 'vehicle')",
            name="ck_loan_products_type",
        ),
        CheckConstraint("min_amount > 0 AND max_amount >= min_amount", name="ck_loan_products_amount"),
        CheckConstraint(
            "min_interest_rate >= 0 AND max_interest_rate >= min_interest_rate",
            name="ck_loan_products_rate",
        ),
        CheckConstraint(
            "min_tenure_months > 0 AND max_tenure_months >= min_tenure_months",
            name="ck_loan_products_tenure",
        ),
    )

    applications: Mapped[List["LoanApplication"]] = relationship(back_populates="loan_product")
    loans: Mapped[List["Loan"]] = relationship(back_populates="loan_product")


class LoanApplication(Base):
    __tablename__ = "loan_applications"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    application_number: Mapped[str] = mapped_column(String(40), unique=True, nullable=False, index=True)
    customer_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    loan_product_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("loan_products.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    assigned_officer_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True
    )
    loan_type: Mapped[str] = mapped_column(String(40), nullable=False, index=True)
    status: Mapped[str] = mapped_column(String(30), nullable=False, default="submitted", index=True)
    status_history: Mapped[List[dict[str, Any]]] = mapped_column(JSON, nullable=False, default=list)

    # Personal snapshot
    applicant_name: Mapped[str] = mapped_column(String(150), nullable=False)
    applicant_email: Mapped[str] = mapped_column(String(255), nullable=False)
    applicant_phone: Mapped[str] = mapped_column(String(30), nullable=False)
    age: Mapped[int] = mapped_column(Integer, nullable=False)
    employment_type: Mapped[str] = mapped_column(String(40), nullable=False)
    residential_status: Mapped[str] = mapped_column(String(40), nullable=False)

    # Financial snapshot
    monthly_income: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    monthly_expenses: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    existing_monthly_emi: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False, default=Decimal("0.00"))
    employment_duration_months: Mapped[int] = mapped_column(Integer, nullable=False)
    credit_score: Mapped[int] = mapped_column(Integer, nullable=False)
    requested_amount: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    requested_tenure_months: Mapped[int] = mapped_column(Integer, nullable=False)
    interest_rate: Mapped[Decimal] = mapped_column(Numeric(5, 2), nullable=False)
    purpose: Mapped[str] = mapped_column(Text, nullable=False, default="")

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow, index=True)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow
    )

    __table_args__ = (
        CheckConstraint(
            "status IN ('submitted', 'under_review', 'documents_required', 'approved', 'rejected', 'disbursed', 'closed')",
            name="ck_loan_applications_status",
        ),
        CheckConstraint("requested_amount > 0", name="ck_loan_applications_amount"),
        CheckConstraint("requested_tenure_months > 0", name="ck_loan_applications_tenure"),
        CheckConstraint("monthly_income > 0", name="ck_loan_applications_income"),
        Index("ix_loan_app_status_created", "status", "created_at"),
    )

    customer: Mapped["User"] = relationship(
        back_populates="applications", foreign_keys=[customer_id]
    )
    assigned_officer: Mapped[Optional["User"]] = relationship(
        back_populates="assigned_applications", foreign_keys=[assigned_officer_id]
    )
    loan_product: Mapped["LoanProduct"] = relationship(back_populates="applications")
    risk_assessments: Mapped[List["CreditRiskAssessment"]] = relationship(
        back_populates="application", cascade="all, delete-orphan", order_by="CreditRiskAssessment.created_at.desc()"
    )
    notes: Mapped[List["ApplicationNote"]] = relationship(
        back_populates="application", cascade="all, delete-orphan", order_by="ApplicationNote.created_at.desc()"
    )
    loan: Mapped[Optional["Loan"]] = relationship(back_populates="application", uselist=False)


class CreditRiskAssessment(Base):
    __tablename__ = "credit_risk_assessments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    application_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("loan_applications.id", ondelete="CASCADE"), nullable=False, index=True
    )
    assessed_by_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    default_probability: Mapped[float] = mapped_column(Float, nullable=False)
    risk_category: Mapped[str] = mapped_column(String(20), nullable=False, index=True)
    debt_to_income_ratio: Mapped[Decimal] = mapped_column(Numeric(8, 4), nullable=False)
    loan_to_income_ratio: Mapped[Decimal] = mapped_column(Numeric(8, 4), nullable=False)
    model_name: Mapped[str] = mapped_column(String(80), nullable=False)
    contributing_factors: Mapped[List[dict[str, Any]]] = mapped_column(JSON, nullable=False, default=list)
    risk_explanation: Mapped[str] = mapped_column(Text, nullable=False)
    suggested_actions: Mapped[List[str]] = mapped_column(JSON, nullable=False, default=list)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow
    )

    __table_args__ = (
        CheckConstraint("risk_category IN ('low', 'medium', 'high')", name="ck_risk_category"),
        CheckConstraint(
            "default_probability >= 0.0 AND default_probability <= 1.0",
            name="ck_risk_probability",
        ),
    )

    application: Mapped["LoanApplication"] = relationship(back_populates="risk_assessments")


class Loan(Base):
    __tablename__ = "loans"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    loan_number: Mapped[str] = mapped_column(String(40), unique=True, nullable=False, index=True)
    application_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("loan_applications.id", ondelete="RESTRICT"), unique=True, nullable=False
    )
    customer_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    loan_product_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("loan_products.id", ondelete="RESTRICT"), nullable=False
    )
    principal_amount: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    interest_rate: Mapped[Decimal] = mapped_column(Numeric(5, 2), nullable=False)
    tenure_months: Mapped[int] = mapped_column(Integer, nullable=False)
    monthly_emi: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    total_interest_payable: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    total_repayment_amount: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    outstanding_principal: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    outstanding_interest: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="active", index=True)
    disbursed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)
    next_due_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow
    )

    __table_args__ = (
        CheckConstraint("status IN ('active', 'closed', 'defaulted')", name="ck_loans_status"),
        CheckConstraint("principal_amount > 0", name="ck_loans_principal"),
    )

    application: Mapped["LoanApplication"] = relationship(back_populates="loan")
    customer: Mapped["User"] = relationship(back_populates="loans")
    loan_product: Mapped["LoanProduct"] = relationship(back_populates="loans")
    schedules: Mapped[List["RepaymentSchedule"]] = relationship(
        back_populates="loan", cascade="all, delete-orphan", order_by="RepaymentSchedule.installment_number"
    )
    repayments: Mapped[List["Repayment"]] = relationship(
        back_populates="loan", cascade="all, delete-orphan", order_by="Repayment.payment_date.desc()"
    )


class RepaymentSchedule(Base):
    __tablename__ = "repayment_schedules"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    loan_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("loans.id", ondelete="CASCADE"), nullable=False, index=True
    )
    installment_number: Mapped[int] = mapped_column(Integer, nullable=False)
    due_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    opening_balance: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    emi_amount: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    principal_component: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    interest_component: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    closing_balance: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    paid_amount: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False, default=Decimal("0.00"))
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="upcoming", index=True)
    paid_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow
    )

    __table_args__ = (
        UniqueConstraint("loan_id", "installment_number", name="uq_schedule_loan_installment"),
        CheckConstraint(
            "status IN ('upcoming', 'paid', 'overdue', 'partially_paid')",
            name="ck_schedule_status",
        ),
    )

    loan: Mapped["Loan"] = relationship(back_populates="schedules")
    repayments: Mapped[List["Repayment"]] = relationship(back_populates="schedule")


class Repayment(Base):
    __tablename__ = "repayments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    receipt_number: Mapped[str] = mapped_column(String(40), unique=True, nullable=False, index=True)
    loan_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("loans.id", ondelete="CASCADE"), nullable=False, index=True
    )
    schedule_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("repayment_schedules.id", ondelete="SET NULL"), nullable=True
    )
    customer_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    amount_paid: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    principal_paid: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    interest_paid: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    payment_date: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow, index=True)
    payment_method: Mapped[str] = mapped_column(String(40), nullable=False, default="simulated_ach")
    notes: Mapped[str] = mapped_column(Text, nullable=False, default="")
    recorded_by_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow
    )

    __table_args__ = (CheckConstraint("amount_paid > 0", name="ck_repayments_amount"),)

    loan: Mapped["Loan"] = relationship(back_populates="repayments")
    schedule: Mapped[Optional["RepaymentSchedule"]] = relationship(back_populates="repayments")


class ApplicationNote(Base):
    __tablename__ = "application_notes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    application_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("loan_applications.id", ondelete="CASCADE"), nullable=False, index=True
    )
    author_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    note: Mapped[str] = mapped_column(Text, nullable=False)
    recommendation: Mapped[Optional[str]] = mapped_column(String(40), nullable=True)
    is_internal: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow
    )

    application: Mapped["LoanApplication"] = relationship(back_populates="notes")
    author: Mapped["User"] = relationship()


class Notification(Base):
    __tablename__ = "notifications"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    category: Mapped[str] = mapped_column(String(30), nullable=False, default="system")
    link_url: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    is_read: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow
    )

    user: Mapped["User"] = relationship(back_populates="notifications")


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    actor_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True
    )
    action: Mapped[str] = mapped_column(String(80), nullable=False, index=True)
    entity_type: Mapped[str] = mapped_column(String(60), nullable=False, index=True)
    entity_id: Mapped[str] = mapped_column(String(60), nullable=False)
    details: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    ip_address: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow, index=True)

    actor: Mapped[Optional["User"]] = relationship()

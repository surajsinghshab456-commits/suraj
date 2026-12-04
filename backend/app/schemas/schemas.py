from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
from typing import Any, List, Literal, Optional

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator, model_validator


UserRole = Literal["admin", "loan_officer", "customer"]
LoanType = Literal["personal", "home", "education", "business", "vehicle"]
ApplicationStatus = Literal[
    "submitted",
    "under_review",
    "documents_required",
    "approved",
    "rejected",
    "disbursed",
    "closed",
]
EmploymentType = Literal["salaried", "self_employed", "business_owner", "freelancer", "student"]
ResidentialStatus = Literal["owned", "rented", "mortgaged", "living_with_family"]


# ---------- Auth & Users ----------
class RegisterRequest(BaseModel):
    email: EmailStr
    full_name: str = Field(..., min_length=2, max_length=150)
    password: str = Field(..., min_length=8, max_length=128)
    phone: Optional[str] = Field(default=None, max_length=30)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=1)


class UserProfileUpdate(BaseModel):
    full_name: Optional[str] = Field(default=None, min_length=2, max_length=150)
    phone: Optional[str] = Field(default=None, max_length=30)
    age: Optional[int] = Field(default=None, ge=18, le=100)
    residential_status: Optional[ResidentialStatus] = None
    employment_type: Optional[EmploymentType] = None
    employment_duration_months: Optional[int] = Field(default=None, ge=0, le=600)
    monthly_income: Optional[Decimal] = Field(default=None, ge=0)
    monthly_expenses: Optional[Decimal] = Field(default=None, ge=0)
    existing_monthly_emi: Optional[Decimal] = Field(default=None, ge=0)
    credit_score: Optional[int] = Field(default=None, ge=300, le=900)
    address: Optional[str] = Field(default=None, max_length=300)


class ChangePasswordRequest(BaseModel):
    current_password: str = Field(..., min_length=1)
    new_password: str = Field(..., min_length=8, max_length=128)


class AdminUserCreate(BaseModel):
    email: EmailStr
    full_name: str = Field(..., min_length=2, max_length=150)
    password: str = Field(..., min_length=8, max_length=128)
    role: UserRole = "customer"
    phone: Optional[str] = Field(default=None, max_length=30)


class AdminUserUpdate(BaseModel):
    full_name: Optional[str] = Field(default=None, min_length=2, max_length=150)
    role: Optional[UserRole] = None
    is_active: Optional[bool] = None
    phone: Optional[str] = Field(default=None, max_length=30)


class CustomerProfileOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    age: int
    phone: Optional[str]
    residential_status: str
    employment_type: str
    employment_duration_months: int
    monthly_income: Decimal
    monthly_expenses: Decimal
    existing_monthly_emi: Decimal
    credit_score: int
    address: Optional[str]
    updated_at: datetime


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: EmailStr
    full_name: str
    role: str
    phone: Optional[str]
    is_active: bool
    created_at: datetime
    customer_profile: Optional[CustomerProfileOut] = None


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


# ---------- Loan Products ----------
class LoanProductCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=120)
    loan_type: LoanType
    min_amount: Decimal = Field(..., gt=0)
    max_amount: Decimal = Field(..., gt=0)
    min_interest_rate: Decimal = Field(..., ge=0, le=60)
    max_interest_rate: Decimal = Field(..., ge=0, le=60)
    min_tenure_months: int = Field(..., ge=1, le=480)
    max_tenure_months: int = Field(..., ge=1, le=480)
    description: str = Field(default="", max_length=1000)
    is_active: bool = True

    @model_validator(mode="after")
    def check_ranges(self) -> "LoanProductCreate":
        if self.max_amount < self.min_amount:
            raise ValueError("max_amount must be >= min_amount")
        if self.max_interest_rate < self.min_interest_rate:
            raise ValueError("max_interest_rate must be >= min_interest_rate")
        if self.max_tenure_months < self.min_tenure_months:
            raise ValueError("max_tenure_months must be >= min_tenure_months")
        return self


class LoanProductUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=2, max_length=120)
    loan_type: Optional[LoanType] = None
    min_amount: Optional[Decimal] = Field(default=None, gt=0)
    max_amount: Optional[Decimal] = Field(default=None, gt=0)
    min_interest_rate: Optional[Decimal] = Field(default=None, ge=0, le=60)
    max_interest_rate: Optional[Decimal] = Field(default=None, ge=0, le=60)
    min_tenure_months: Optional[int] = Field(default=None, ge=1, le=480)
    max_tenure_months: Optional[int] = Field(default=None, ge=1, le=480)
    description: Optional[str] = Field(default=None, max_length=1000)
    is_active: Optional[bool] = None


class LoanProductOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    loan_type: str
    min_amount: Decimal
    max_amount: Decimal
    min_interest_rate: Decimal
    max_interest_rate: Decimal
    min_tenure_months: int
    max_tenure_months: int
    description: str
    is_active: bool
    created_at: datetime
    updated_at: datetime


# ---------- EMI Calculator ----------
class EMICalculateRequest(BaseModel):
    principal: Decimal = Field(..., gt=0, le=Decimal("100000000"))
    annual_interest_rate: Decimal = Field(..., ge=0, le=Decimal("60"))
    tenure_months: int = Field(..., ge=1, le=480)
    start_date: Optional[date] = None


class AmortizationRow(BaseModel):
    installment_number: int
    payment_date: date
    opening_balance: Decimal
    emi_amount: Decimal
    principal_component: Decimal
    interest_component: Decimal
    closing_balance: Decimal


class EMICalculateResponse(BaseModel):
    principal: Decimal
    annual_interest_rate: Decimal
    tenure_months: int
    monthly_emi: Decimal
    total_interest: Decimal
    total_repayment: Decimal
    interest_percentage: float
    principal_percentage: float
    schedule: List[AmortizationRow]


# ---------- Credit Risk & Eligibility ----------
class CreditRiskAssessRequest(BaseModel):
    application_id: Optional[int] = None
    monthly_income: Optional[Decimal] = Field(default=None, gt=0)
    monthly_expenses: Optional[Decimal] = Field(default=None, ge=0)
    existing_emi: Optional[Decimal] = Field(default=None, ge=0)
    credit_score: Optional[int] = Field(default=None, ge=300, le=900)
    requested_loan_amount: Optional[Decimal] = Field(default=None, gt=0)
    loan_tenure: Optional[int] = Field(default=None, ge=1, le=480)
    employment_duration: Optional[int] = Field(default=None, ge=0, le=600)
    employment_type: Optional[EmploymentType] = None


class ContributingFactor(BaseModel):
    factor: str
    impact: Literal["increases_risk", "reduces_risk", "neutral"]
    detail: str
    weight: float


class CreditRiskAssessmentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: Optional[int] = None
    application_id: Optional[int] = None
    default_probability: float
    risk_category: Literal["low", "medium", "high"]
    debt_to_income_ratio: Decimal
    loan_to_income_ratio: Decimal
    model_name: str
    contributing_factors: List[ContributingFactor]
    risk_explanation: str
    suggested_actions: List[str]
    educational_disclaimer: str = (
        "Educational synthetic model estimate only. Cannot establish real-world creditworthiness "
        "or substitute for regulated manual underwriting."
    )
    created_at: Optional[datetime] = None


class EligibilityCheckRequest(BaseModel):
    monthly_income: Decimal = Field(..., gt=0)
    existing_monthly_emi: Decimal = Field(default=Decimal("0.00"), ge=0)
    monthly_expenses: Decimal = Field(..., ge=0)
    credit_score: int = Field(..., ge=300, le=900)
    employment_type: EmploymentType
    employment_duration_months: int = Field(default=24, ge=0, le=600)
    requested_loan_amount: Decimal = Field(..., gt=0)
    loan_tenure_months: int = Field(..., ge=1, le=480)
    interest_rate: Decimal = Field(..., ge=0, le=60)


class EligibilityCheckResponse(BaseModel):
    debt_to_income_ratio: Decimal
    total_debt_service_ratio: Decimal
    estimated_emi: Decimal
    disposable_monthly_income: Decimal
    post_emi_surplus: Decimal
    loan_to_income_ratio: Decimal
    repayment_burden_percent: float
    indicative_status: Literal["favorable", "review_required", "high_burden"]
    risk_assessment: CreditRiskAssessmentOut
    financial_warnings: List[str]
    verification_steps: List[str]
    disclaimer: str


# ---------- Loan Applications ----------
class LoanApplicationCreate(BaseModel):
    loan_product_id: int
    applicant_name: str = Field(..., min_length=2, max_length=150)
    applicant_email: EmailStr
    applicant_phone: str = Field(..., min_length=5, max_length=30)
    age: int = Field(..., ge=18, le=100)
    employment_type: EmploymentType
    residential_status: ResidentialStatus
    monthly_income: Decimal = Field(..., gt=0)
    monthly_expenses: Decimal = Field(..., ge=0)
    existing_monthly_emi: Decimal = Field(default=Decimal("0.00"), ge=0)
    employment_duration_months: int = Field(..., ge=0, le=600)
    credit_score: int = Field(..., ge=300, le=900)
    requested_amount: Decimal = Field(..., gt=0)
    requested_tenure_months: int = Field(..., ge=1, le=480)
    interest_rate: Optional[Decimal] = Field(default=None, ge=0, le=60)
    purpose: str = Field(default="", max_length=1000)


class LoanApplicationUpdate(BaseModel):
    applicant_phone: Optional[str] = Field(default=None, min_length=5, max_length=30)
    residential_status: Optional[ResidentialStatus] = None
    employment_type: Optional[EmploymentType] = None
    monthly_income: Optional[Decimal] = Field(default=None, gt=0)
    monthly_expenses: Optional[Decimal] = Field(default=None, ge=0)
    existing_monthly_emi: Optional[Decimal] = Field(default=None, ge=0)
    employment_duration_months: Optional[int] = Field(default=None, ge=0, le=600)
    requested_amount: Optional[Decimal] = Field(default=None, gt=0)
    requested_tenure_months: Optional[int] = Field(default=None, ge=1, le=480)
    interest_rate: Optional[Decimal] = Field(default=None, ge=0, le=60)
    purpose: Optional[str] = Field(default=None, max_length=1000)
    assigned_officer_id: Optional[int] = None


class ApplicationStatusUpdate(BaseModel):
    status: ApplicationStatus
    note: str = Field(default="", max_length=1000)
    assigned_officer_id: Optional[int] = None


class ApplicationNoteCreate(BaseModel):
    note: str = Field(..., min_length=2, max_length=2000)
    recommendation: Optional[
        Literal["recommend_approve", "recommend_review", "recommend_documents", "recommend_reject"]
    ] = None
    is_internal: bool = True


class ApplicationNoteOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    application_id: int
    author_id: int
    author_name: Optional[str] = None
    author_role: Optional[str] = None
    note: str
    recommendation: Optional[str]
    is_internal: bool
    created_at: datetime


class LoanApplicationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    application_number: str
    customer_id: int
    loan_product_id: int
    loan_product_name: Optional[str] = None
    assigned_officer_id: Optional[int]
    assigned_officer_name: Optional[str] = None
    loan_type: str
    status: str
    status_history: List[dict[str, Any]]
    applicant_name: str
    applicant_email: str
    applicant_phone: str
    age: int
    employment_type: str
    residential_status: str
    monthly_income: Decimal
    monthly_expenses: Decimal
    existing_monthly_emi: Decimal
    employment_duration_months: int
    credit_score: int
    requested_amount: Decimal
    requested_tenure_months: int
    interest_rate: Decimal
    purpose: str
    latest_risk: Optional[CreditRiskAssessmentOut] = None
    created_at: datetime
    updated_at: datetime


class PaginatedApplicationsResponse(BaseModel):
    items: List[LoanApplicationOut]
    total: int
    page: int
    page_size: int
    total_pages: int


# ---------- Loans & Repayments ----------
class RepaymentScheduleOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    loan_id: int
    installment_number: int
    due_date: date
    opening_balance: Decimal
    emi_amount: Decimal
    principal_component: Decimal
    interest_component: Decimal
    closing_balance: Decimal
    paid_amount: Decimal
    status: str
    paid_at: Optional[datetime]


class RepaymentCreate(BaseModel):
    loan_id: int
    amount_paid: Decimal = Field(..., gt=0)
    schedule_id: Optional[int] = None
    payment_method: Literal["simulated_ach", "simulated_wire", "simulated_card"] = "simulated_ach"
    notes: str = Field(default="", max_length=500)


class RepaymentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    receipt_number: str
    loan_id: int
    loan_number: Optional[str] = None
    schedule_id: Optional[int]
    customer_id: int
    customer_name: Optional[str] = None
    amount_paid: Decimal
    principal_paid: Decimal
    interest_paid: Decimal
    payment_date: datetime
    payment_method: str
    notes: str
    recorded_by_id: int


class LoanOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    loan_number: str
    application_id: int
    customer_id: int
    customer_name: Optional[str] = None
    loan_product_id: int
    loan_product_name: Optional[str] = None
    loan_type: Optional[str] = None
    principal_amount: Decimal
    interest_rate: Decimal
    tenure_months: int
    monthly_emi: Decimal
    total_interest_payable: Decimal
    total_repayment_amount: Decimal
    outstanding_principal: Decimal
    outstanding_interest: Decimal
    status: str
    disbursed_at: datetime
    next_due_date: Optional[date]
    overdue_count: int = 0


# ---------- Notifications ----------
class NotificationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    title: str
    message: str
    category: str
    link_url: Optional[str]
    is_read: bool
    created_at: datetime


# ---------- Customers ----------
class CustomerSummaryOut(BaseModel):
    user: UserOut
    total_applications: int
    approved_applications: int
    active_loans_count: int
    total_borrowed: Decimal
    total_outstanding: Decimal
    overdue_installments: int

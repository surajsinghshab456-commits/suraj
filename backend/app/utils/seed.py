"""
Database Seeding Script for LoanWise AI (Synthetic Educational Data Only).

Creates:
- 1 Administrator account
- 2 Loan Officer accounts
- 10 Synthetic Customer accounts with CustomerProfiles
- 5 Loan Products (Personal, Home, Education, Business, Vehicle)
- 55 Synthetic Loan Applications across 6 months and all statuses
- Real ML-computed Credit Risk Assessments
- Active & Closed Loans with Repayment Schedules (including overdue & upcoming)
- Simulated Repayments, Application Notes, Notifications, and Audit Logs
"""

from __future__ import annotations

import random
import sys
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path

# Allow running directly as `python -m app.utils.seed` or `python app/utils/seed.py`
BACKEND_DIR = Path(__file__).resolve().parent.parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from sqlalchemy.orm import Session

from app.core.database import Base, SessionLocal, engine
from app.core.security import hash_password
from app.ml.risk_engine import risk_engine
from app.models import (
    ApplicationNote,
    CreditRiskAssessment,
    CustomerProfile,
    LoanApplication,
    LoanProduct,
    User,
)
from app.services.audit_service import log_audit_event
from app.services.loan_service import (
    disburse_loan_from_application,
    record_repayment,
    refresh_overdue_statuses,
)
from app.services.notification_service import create_notification


DEMO_CUSTOMERS = [
    ("Aarav Patel", "customer1@loanwise.ai", 31, "salaried", "rented", 48, 7200, 2600, 450, 765),
    ("Maya Lin", "customer2@loanwise.ai", 28, "salaried", "rented", 36, 6100, 2200, 300, 740),
    ("Daniel Brooks", "customer3@loanwise.ai", 39, "business_owner", "owned", 84, 12500, 4800, 1400, 710),
    ("Sofia Martinez", "customer4@loanwise.ai", 24, "student", "living_with_family", 12, 2400, 1100, 200, 655),
    ("Liam O'Connor", "customer5@loanwise.ai", 44, "self_employed", "mortgaged", 108, 9400, 3900, 2100, 625),
    ("Priya Nair", "customer6@loanwise.ai", 34, "salaried", "owned", 72, 8800, 3000, 500, 790),
    ("Noah Kim", "customer7@loanwise.ai", 29, "freelancer", "rented", 18, 4900, 2400, 950, 595),
    ("Elena Rossi", "customer8@loanwise.ai", 37, "salaried", "mortgaged", 96, 10200, 3600, 1100, 755),
    ("Marcus Vance", "customer9@loanwise.ai", 41, "business_owner", "owned", 60, 7800, 4100, 2650, 560),
    ("Hannah Abbott", "customer10@loanwise.ai", 26, "salaried", "rented", 22, 5300, 2000, 150, 705),
]

DEMO_PRODUCTS = [
    {
        "name": "FlexiPersonal Standard",
        "loan_type": "personal",
        "min_amount": Decimal("2000.00"),
        "max_amount": Decimal("50000.00"),
        "min_interest_rate": Decimal("8.50"),
        "max_interest_rate": Decimal("18.00"),
        "min_tenure_months": 12,
        "max_tenure_months": 60,
        "description": "Unsecured personal financing for debt consolidation, medical needs, or major life expenses.",
    },
    {
        "name": "PrimeHome Mortgage",
        "loan_type": "home",
        "min_amount": Decimal("50000.00"),
        "max_amount": Decimal("450000.00"),
        "min_interest_rate": Decimal("5.75"),
        "max_interest_rate": Decimal("9.50"),
        "min_tenure_months": 60,
        "max_tenure_months": 300,
        "description": "Long-term residential financing with competitive fixed-rate amortization schedules.",
    },
    {
        "name": "ScholarBridge Education Loan",
        "loan_type": "education",
        "min_amount": Decimal("3000.00"),
        "max_amount": Decimal("120000.00"),
        "min_interest_rate": Decimal("4.50"),
        "max_interest_rate": Decimal("10.50"),
        "min_tenure_months": 24,
        "max_tenure_months": 144,
        "description": "Higher-education tuition and living support financing for accredited degree programs.",
    },
    {
        "name": "Apex Growth Business Credit",
        "loan_type": "business",
        "min_amount": Decimal("10000.00"),
        "max_amount": Decimal("250000.00"),
        "min_interest_rate": Decimal("7.50"),
        "max_interest_rate": Decimal("15.50"),
        "min_tenure_months": 12,
        "max_tenure_months": 84,
        "description": "Working capital and equipment expansion financing for small and mid-sized enterprises.",
    },
    {
        "name": "AutoDrive Vehicle Finance",
        "loan_type": "vehicle",
        "min_amount": Decimal("5000.00"),
        "max_amount": Decimal("90000.00"),
        "min_interest_rate": Decimal("6.25"),
        "max_interest_rate": Decimal("13.50"),
        "min_tenure_months": 12,
        "max_tenure_months": 72,
        "description": "Structured financing for new and certified pre-owned passenger or commercial vehicles.",
    },
]

PURPOSES = {
    "personal": ["Medical bill consolidation", "Home renovation", "Emergency family travel", "High-interest card payoff"],
    "home": ["Primary residence purchase", "Townhouse acquisition", "First-time home buyer mortgage"],
    "education": ["MS Data Science tuition", "MBA program funding", "Undergraduate engineering semester fees"],
    "business": ["Inventory expansion", "CNC machinery upgrade", "Retail storefront buildout", "SaaS working capital"],
    "vehicle": ["Hybrid commuter sedan", "Electric SUV purchase", "Delivery van acquisition"],
}


def seed_database(db: Session) -> None:
    if db.query(User).count() > 0:
        print("Database already contains users; skipping seed.")
        return

    rng = random.Random(2026)
    now = datetime.now(timezone.utc)

    # 1. Admin & Loan Officers
    admin = User(
        email="admin@loanwise.ai",
        full_name="Victoria Sterling",
        password_hash=hash_password("Admin@1234"),
        role="admin",
        phone="+1-555-0100",
        is_active=True,
    )
    officer1 = User(
        email="officer1@loanwise.ai",
        full_name="Ethan Caldwell",
        password_hash=hash_password("Officer@1234"),
        role="loan_officer",
        phone="+1-555-0101",
        is_active=True,
    )
    officer2 = User(
        email="officer2@loanwise.ai",
        full_name="Nadia Vance",
        password_hash=hash_password("Officer@1234"),
        role="loan_officer",
        phone="+1-555-0102",
        is_active=True,
    )
    db.add_all([admin, officer1, officer2])
    db.flush()

    # 2. Customers + Profiles
    customer_users: list[User] = []
    cust_pw = hash_password("Customer@1234")
    for idx, (name, email, age, emp_type, res, emp_dur, inc, exp, emi, score) in enumerate(DEMO_CUSTOMERS, start=1):
        u = User(
            email=email,
            full_name=name,
            password_hash=cust_pw,
            role="customer",
            phone=f"+1-555-02{idx:02d}",
            is_active=True,
        )
        db.add(u)
        db.flush()
        prof = CustomerProfile(
            user_id=u.id,
            age=age,
            phone=u.phone,
            residential_status=res,
            employment_type=emp_type,
            employment_duration_months=emp_dur,
            monthly_income=Decimal(str(inc)),
            monthly_expenses=Decimal(str(exp)),
            existing_monthly_emi=Decimal(str(emi)),
            credit_score=score,
            address=f"{100 + idx * 17} Market Street, Suite {idx}B",
        )
        db.add(prof)
        customer_users.append(u)
    db.flush()

    # 3. Loan Products
    products: list[LoanProduct] = []
    for pdata in DEMO_PRODUCTS:
        p = LoanProduct(**pdata, is_active=True)
        db.add(p)
        products.append(p)
    db.flush()

    # 4. 55 Synthetic Loan Applications across 6 months and all statuses
    status_pool = (
        ["disbursed"] * 18
        + ["approved"] * 7
        + ["under_review"] * 9
        + ["submitted"] * 7
        + ["documents_required"] * 5
        + ["rejected"] * 6
        + ["closed"] * 3
    )
    rng.shuffle(status_pool)

    officers = [officer1, officer2]

    for i, target_status in enumerate(status_pool, start=1):
        cust = customer_users[(i - 1) % len(customer_users)]
        prof = cust.customer_profile
        assert prof is not None

        prod = products[i % len(products)]
        officer = officers[i % len(officers)]

        # Spread created dates across last 175 days (approx 6 months)
        days_ago = int(175 - (i / len(status_pool)) * 170) + rng.randint(0, 5)
        days_ago = max(2, min(180, days_ago))
        created_dt = now - timedelta(days=days_ago)

        min_a = float(prod.min_amount)
        max_a = float(prod.max_amount)
        req_amt = Decimal(str(round(rng.uniform(min_a, min(max_a, min_a + (max_a - min_a) * 0.65)), -2)))

        tenure_choices = [t for t in [12, 24, 36, 48, 60, 84, 120, 180, 240] if prod.min_tenure_months <= t <= prod.max_tenure_months]
        req_tenure = rng.choice(tenure_choices) if tenure_choices else prod.min_tenure_months
        rate = Decimal(str(round(rng.uniform(float(prod.min_interest_rate), float(prod.max_interest_rate)), 2)))

        # Slight variation around profile financials to enrich dataset realism
        inc = prof.monthly_income
        exp = prof.monthly_expenses
        emi = prof.existing_monthly_emi
        score = prof.credit_score
        if target_status == "rejected":
            score = max(460, score - rng.randint(80, 160))
            emi = emi + Decimal("650.00")

        history = [
            {
                "status": "submitted",
                "timestamp": created_dt.isoformat(),
                "changed_by": cust.full_name,
                "note": "Synthetic demonstration application submitted.",
            }
        ]
        if target_status != "submitted":
            history.append(
                {
                    "status": "under_review",
                    "timestamp": (created_dt + timedelta(days=1)).isoformat(),
                    "changed_by": officer.full_name,
                    "note": "Assigned for credit risk and affordability verification.",
                }
            )
        if target_status == "documents_required":
            history.append(
                {
                    "status": "documents_required",
                    "timestamp": (created_dt + timedelta(days=2)).isoformat(),
                    "changed_by": officer.full_name,
                    "note": "Requested latest 3 months bank statements for income verification.",
                }
            )
        elif target_status == "rejected":
            history.append(
                {
                    "status": "rejected",
                    "timestamp": (created_dt + timedelta(days=3)).isoformat(),
                    "changed_by": admin.full_name,
                    "note": "Declined after manual affordability and debt-service review.",
                }
            )
        elif target_status in ("approved", "disbursed", "closed"):
            history.append(
                {
                    "status": "approved",
                    "timestamp": (created_dt + timedelta(days=2)).isoformat(),
                    "changed_by": admin.full_name,
                    "note": "Approved following satisfactory risk and income review.",
                }
            )
        if target_status in ("disbursed", "closed"):
            history.append(
                {
                    "status": "disbursed",
                    "timestamp": (created_dt + timedelta(days=3)).isoformat(),
                    "changed_by": admin.full_name,
                    "note": "Simulated funds disbursed and amortization schedule activated.",
                }
            )

        app = LoanApplication(
            application_number=f"LW-2026-{i:04d}",
            customer_id=cust.id,
            loan_product_id=prod.id,
            assigned_officer_id=officer.id,
            loan_type=prod.loan_type,
            status=target_status,
            status_history=history,
            applicant_name=cust.full_name,
            applicant_email=cust.email,
            applicant_phone=cust.phone or "+1-555-0200",
            age=prof.age,
            employment_type=prof.employment_type,
            residential_status=prof.residential_status,
            monthly_income=inc,
            monthly_expenses=exp,
            existing_monthly_emi=emi,
            employment_duration_months=prof.employment_duration_months,
            credit_score=score,
            requested_amount=req_amt,
            requested_tenure_months=req_tenure,
            interest_rate=rate,
            purpose=rng.choice(PURPOSES[prod.loan_type]),
            created_at=created_dt,
            updated_at=created_dt + timedelta(days=2),
        )
        db.add(app)
        db.flush()

        # Real ML Credit Risk Assessment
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
        db.add(
            CreditRiskAssessment(
                application_id=app.id,
                assessed_by_id=officer.id,
                default_probability=risk_out.default_probability,
                risk_category=risk_out.risk_category,
                debt_to_income_ratio=risk_out.debt_to_income_ratio,
                loan_to_income_ratio=risk_out.loan_to_income_ratio,
                model_name=risk_out.model_name,
                contributing_factors=[f.model_dump() for f in risk_out.contributing_factors],
                risk_explanation=risk_out.risk_explanation,
                suggested_actions=risk_out.suggested_actions,
                created_at=created_dt + timedelta(hours=6),
            )
        )

        # Officer notes on reviewed apps
        if target_status != "submitted":
            rec = (
                "recommend_approve"
                if target_status in ("approved", "disbursed", "closed")
                else "recommend_reject"
                if target_status == "rejected"
                else "recommend_documents"
                if target_status == "documents_required"
                else "recommend_review"
            )
            db.add(
                ApplicationNote(
                    application_id=app.id,
                    author_id=officer.id,
                    note=f"Reviewed borrower DTI ({float(risk_out.debt_to_income_ratio):.1%}) and credit profile (score {app.credit_score}). {risk_out.suggested_actions[0]}",
                    recommendation=rec,
                    is_internal=True,
                    created_at=created_dt + timedelta(days=1),
                )
            )

        # Disburse loans & simulate repayments
        if target_status in ("disbursed", "closed"):
            disb_dt = created_dt + timedelta(days=3)
            loan = disburse_loan_from_application(db, app, disbursed_at=disb_dt)

            if target_status == "closed":
                # Pay off full balance
                full_due = Decimal(loan.outstanding_principal) + Decimal(loan.outstanding_interest)
                record_repayment(
                    db,
                    loan=loan,
                    amount_paid=full_due,
                    recorded_by=admin,
                    payment_method="simulated_wire",
                    notes="Full early payoff simulation.",
                    payment_date=disb_dt + timedelta(days=25),
                )
            else:
                # Pay 1 to 3 installments depending on age of loan, leaving 3 loans with an overdue installment for PAR testing
                months_elapsed = max(0, (now - disb_dt).days // 30)
                num_to_pay = max(0, months_elapsed - (1 if i % 5 == 0 else 0))
                num_to_pay = min(num_to_pay, 3)
                for p_idx in range(num_to_pay):
                    if loan.status == "closed":
                        break
                    pay_dt = disb_dt + timedelta(days=30 * (p_idx + 1))
                    if pay_dt > now:
                        pay_dt = now - timedelta(days=1)
                    record_repayment(
                        db,
                        loan=loan,
                        amount_paid=Decimal(loan.monthly_emi),
                        recorded_by=cust,
                        payment_method="simulated_ach",
                        notes=f"Scheduled installment #{p_idx + 1} payment.",
                        payment_date=pay_dt,
                    )

    refresh_overdue_statuses(db)

    # Seed helpful notifications
    create_notification(
        db,
        user_id=admin.id,
        title="LoanWise AI Demo Environment Initialized",
        message="55 synthetic applications, 5 loan products, and trained ML credit risk scores are ready for review.",
        category="system",
        link_url="/admin/dashboard",
    )
    create_notification(
        db,
        user_id=officer1.id,
        title="Assigned Underwriting Queue Ready",
        message="You have applications awaiting manual risk verification and officer review notes.",
        category="application",
        link_url="/officer/applications",
    )
    create_notification(
        db,
        user_id=customer_users[0].id,
        title="Repayment Schedule Available",
        message="View your active loan amortization schedule and simulate upcoming EMI payments.",
        category="repayment",
        link_url="/customer/loans",
    )

    log_audit_event(
        db,
        actor_id=admin.id,
        action="database_seeded",
        entity_type="system",
        entity_id="seed",
        details={"applications": len(status_pool), "customers": len(customer_users), "products": len(products)},
    )
    db.commit()
    print(f"Successfully seeded LoanWise AI database with {len(status_pool)} synthetic applications.")


def main() -> None:
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_database(db)
    finally:
        db.close()


if __name__ == "__main__":
    main()

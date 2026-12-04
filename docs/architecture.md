# LoanWise AI — System Architecture & ML Model Card

## 1. System Overview

LoanWise AI is an educational full-stack FinTech SaaS platform built on a decoupled client-server architecture:

- **Frontend**: Next.js 14 (App Router), React 18, TypeScript, Tailwind CSS, Radix/Shadcn-style UI primitives, Recharts, React Hook Form + Zod.
- **Backend**: Python FastAPI, SQLAlchemy 2.x ORM, Alembic migrations, Pydantic v2 validation, PyJWT + bcrypt authentication, ReportLab (PDF), OpenPyXL (Excel).
- **Machine Learning**: Scikit-learn classification pipeline serialized via Joblib, comparing Logistic Regression, Random Forest, and Gradient Boosting on a 3,000-record synthetic credit dataset.
- **Database**: PostgreSQL (via `docker-compose.yml`) or SQLite fallback for zero-config local development.

## 2. Database Schema (11 Tables)

1. `users` — Accounts, bcrypt password hashes, roles (`admin`, `loan_officer`, `customer`), active flags.
2. `customer_profiles` — Age, residential status, employment details, monthly income/expenses/EMI, credit score.
3. `loan_products` — Configurable product rules across `personal`, `home`, `education`, `business`, and `vehicle`.
4. `loan_applications` — Application snapshot, assigned officer, status, and immutable JSON `status_history` timeline.
5. `credit_risk_assessments` — Predicted default probability, risk category, DTI/LTI ratios, contributing factors, and suggested actions.
6. `loans` — Disbursed loan ledger with Decimal-safe principal, interest, EMI, and next due date.
7. `repayment_schedules` — Full monthly amortization installments (`upcoming`, `paid`, `overdue`, `partially_paid`).
8. `repayments` — Simulated repayment receipts split into `principal_paid` and `interest_paid`.
9. `application_notes` — Officer underwriting notes and recommendations (`internal` or applicant-visible).
10. `notifications` — In-app notification center with read/unread tracking.
11. `audit_logs` — Security and administrative action trail.

## 3. ML Credit Risk Model Card

- **Target**: Binary synthetic default indicator (`defaulted` ∈ {0, 1}).
- **Engineered Features**:
  - `debt_to_income_ratio = existing_emi / monthly_income`
  - `loan_to_income_ratio = requested_loan_amount / (monthly_income * 12)`
- **Preprocessing**: `ColumnTransformer` with median imputation + `StandardScaler` for numeric features, most-frequent imputation + `OneHotEncoder(handle_unknown="ignore")` for `employment_type`.
- **Protected Characteristics Policy**: Race, gender, religion, caste, and marital status are strictly excluded from both dataset generation and model training.
- **Educational Risk Thresholds**:
  - **Low Risk**: Default probability `< 20%`
  - **Medium Risk**: Default probability `20% – 50%`
  - **High Risk**: Default probability `> 50%`
- **Limitations**:
  - Synthetic training data cannot establish real-world creditworthiness.
  - The model is strictly decision-support and never automatically approves or rejects applications.

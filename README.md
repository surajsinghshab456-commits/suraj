# LoanWise AI — Intelligent Loan Management & Credit Risk Analysis Platform

> **Educational FinTech Disclaimer**: LoanWise AI is an educational FinTech simulation using synthetic data only. It does **not** connect to real banking systems, process real financial transactions, or issue legally binding lending decisions. Synthetic ML predictions cannot establish real-world creditworthiness and are strictly decision-support for manual review.

---

## Key Features

- **Role-Based Access Control (RBAC)**: Backend-enforced permissions for **Administrator**, **Loan Officer**, and **Customer** roles with JWT authentication and `bcrypt` password hashing.
- **Admin Portfolio Dashboard**: 8 database-backed KPI cards (Total Applications, Approved, Pending, Rejected, Total Disbursed, Total Outstanding, Average Loan Size, Portfolio at Risk) and 6 interactive Recharts visualizations plus computed AI portfolio insights.
- **Loan Application Lifecycle**: Multi-product loan origination (`personal`, `home`, `education`, `business`, `vehicle`) with search, status/type filters, sorting, pagination, immutable status history timeline, and officer review notes.
- **AI Credit Risk Assessment Engine**: Scikit-learn classification pipeline trained on 3,000 synthetic records comparing Logistic Regression, Random Forest, and Gradient Boosting, serialized via Joblib, with per-applicant explainability and excluded protected attributes.
- **Loan Eligibility Analyzer & EMI Calculator**: Real-time DTI, Loan-to-Income, disposable income surplus, financial warnings, zero-interest support, principal vs. interest split charts, and downloadable amortization schedules.
- **Repayment Management & Reporting**: Simulated repayment processing with principal/interest allocation, overdue detection, in-app notification center, and branded **PDF**, **CSV**, and **Excel** exports.

---

## Demo Login Credentials (Synthetic Data)

| Role | Email | Password |
| :--- | :--- | :--- |
| **Administrator** | `admin@loanwise.ai` | `Admin@1234` |
| **Loan Officer 1** | `officer1@loanwise.ai` | `Officer@1234` |
| **Loan Officer 2** | `officer2@loanwise.ai` | `Officer@1234` |
| **Customer (1–10)** | `customer1@loanwise.ai` … `customer10@loanwise.ai` | `Customer@1234` |

---

## ML Credit Risk Model Evaluation Summary

Evaluated on a stratified 80/20 split of 3,000 synthetic records (2,400 train / 600 test; default rate 21.23%):

| Model | ROC-AUC | F1-Score | Precision | Recall | Accuracy |
| :--- | :---: | :---: | :---: | :---: | :---: |
| Logistic Regression | 0.8194 | 0.5000 | 0.6849 | 0.3937 | 0.8333 |
| **Random Forest (Selected)** | **0.8304** | 0.4456 | 0.6515 | 0.3386 | 0.8217 |
| Gradient Boosting | 0.8245 | 0.5268 | 0.6923 | 0.4252 | 0.8383 |

- **Educational Risk Thresholds**: `< 20%` Low Risk, `20% – 50%` Medium Risk, `> 50%` High Risk.
- **Fairness & Scope**: Protected characteristics (race, religion, caste, gender) are never used as features, and the model never auto-approves or auto-rejects applications.

---

## Project Structure

```text
loanwise-ai/
├── frontend/               # Next.js 14 App Router, TypeScript, Tailwind CSS, Recharts
├── backend/                # FastAPI, SQLAlchemy ORM, Alembic, ReportLab, Pytest
│   ├── app/
│   │   ├── api/            # Modular REST API routers
│   │   ├── core/           # Config, database, JWT/bcrypt & rate limiter
│   │   ├── models/         # 11 SQLAlchemy models
│   │   ├── schemas/        # Pydantic v2 request/response schemas
│   │   ├── services/       # EMI, eligibility, loan/repayment, audit, notifications, reports
│   │   ├── ml/             # Joblib inference & explainability engine
│   │   └── analytics/      # Portfolio KPIs, charts & insights
│   ├── migrations/         # Alembic migration scripts
│   └── tests/              # Pytest API & integration suite
├── ml/                     # Synthetic dataset generator, training scripts, model & metrics
├── docs/                   # System architecture & model card
├── docker-compose.yml
└── .env.example
```

---

## Local Setup & Execution Instructions

### 1. Environment Variables
Copy `.env.example` to `.env` at `loanwise-ai/.env` (defaults use local SQLite `backend/loanwise.db` for immediate startup, or configure `DATABASE_URL` for PostgreSQL).

### 2. Backend & ML Setup
```powershell
cd loanwise-ai\backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt

# Generate synthetic dataset & train/evaluate ML model
.\.venv\Scripts\python.exe ..\ml\training\generate_dataset.py
.\.venv\Scripts\python.exe ..\ml\training\train_model.py

# Apply Alembic database migrations & seed 55 synthetic applications
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m app.utils.seed

# Start FastAPI server (http://localhost:8000, Swagger UI at /docs)
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000
```

### 3. Frontend Setup
```powershell
cd loanwise-ai\frontend
npm install
npm run dev
```
Open `http://localhost:3000` in your browser.

### 4. Docker Compose (PostgreSQL + Backend + Frontend)
```bash
cd loanwise-ai
docker compose up --build
```

---

## Deploying Backend on Render & Frontend on Vercel

### Backend on Render
1. Push the repository to GitHub/GitLab and either use the included `render.yaml` Blueprint or create a **Web Service**:
   - **Root Directory**: `backend`
   - **Runtime**: Python (`3.12.8` via `runtime.txt` / `.python-version`)
   - **Build Command**: `pip install --upgrade pip && pip install -r requirements.txt`
   - **Start Command**: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
   - **Health Check Path**: `/api/health`
2. Attach a Render PostgreSQL database and set `DATABASE_URL` (Render's `postgres://` and `postgresql://` URLs are automatically normalized to `postgresql+psycopg2://`), `SECRET_KEY`, `AUTO_SEED_ON_EMPTY=true`, and `CORS_ORIGINS` (your Vercel URL, while `https://.*\.vercel\.app` is allowed by default via `CORS_ORIGIN_REGEX`).

### Frontend on Vercel
1. Import the repository in Vercel and set **Root Directory** to `frontend`.
2. Set environment variable:
   - `NEXT_PUBLIC_API_URL=https://<your-render-backend>.onrender.com/api`
3. Deploy (uses Next.js `14.2.35`, `npm run build`, and `vercel.json`).

---

## Running Automated Tests & Production Build

### Backend Tests (Pytest)
```powershell
cd loanwise-ai\backend
.\.venv\Scripts\python.exe -m pytest -v
```

### Frontend Tests & Production Build
```powershell
cd loanwise-ai\frontend
npm test
npm run build
```

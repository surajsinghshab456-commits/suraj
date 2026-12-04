from __future__ import annotations

from decimal import Decimal


def _login(client, email: str, password: str) -> str:
    res = client.post("/api/auth/login", json={"email": email, "password": password})
    assert res.status_code == 200, res.text
    return res.json()["access_token"]


def _auth_header(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def test_registration_login_and_me(client):
    reg = client.post(
        "/api/auth/register",
        json={
            "email": "newuser@example.com",
            "full_name": "Alex Mercer",
            "password": "StrongPassword123",
            "phone": "+1-555-9999",
        },
    )
    assert reg.status_code == 201
    data = reg.json()
    assert data["user"]["role"] == "customer"
    assert data["access_token"]

    me = client.get("/api/auth/me", headers=_auth_header(data["access_token"]))
    assert me.status_code == 200
    assert me.json()["email"] == "newuser@example.com"


def test_role_permissions_and_user_isolation(client, seeded_test_actors):
    cust1_token = _login(client, "cust1@test.ai", "Customer@1234")
    cust2_token = _login(client, "cust2@test.ai", "Customer@1234")
    officer_token = _login(client, "officer@test.ai", "Officer@1234")
    admin_token = _login(client, "admin@test.ai", "Admin@1234")
    product_id = seeded_test_actors["product"].id

    # Customer cannot create loan product
    res_prod = client.post(
        "/api/loan-products",
        headers=_auth_header(cust1_token),
        json={
            "name": "Unauthorized Product",
            "loan_type": "personal",
            "min_amount": 1000,
            "max_amount": 5000,
            "min_interest_rate": 5,
            "max_interest_rate": 10,
            "min_tenure_months": 6,
            "max_tenure_months": 24,
        },
    )
    assert res_prod.status_code == 403

    # Customer 1 submits an application
    app_res = client.post(
        "/api/applications",
        headers=_auth_header(cust1_token),
        json={
            "loan_product_id": product_id,
            "applicant_name": "Customer One",
            "applicant_email": "cust1@test.ai",
            "applicant_phone": "+1-555-0001",
            "age": 30,
            "employment_type": "salaried",
            "residential_status": "rented",
            "monthly_income": 7000,
            "monthly_expenses": 2200,
            "existing_monthly_emi": 300,
            "employment_duration_months": 48,
            "credit_score": 760,
            "requested_amount": 15000,
            "requested_tenure_months": 24,
            "interest_rate": 10.0,
            "purpose": "Debt consolidation",
        },
    )
    assert app_res.status_code == 201, app_res.text
    app_id = app_res.json()["id"]
    assert app_res.json()["latest_risk"] is not None

    # Customer 2 CANNOT read Customer 1's application
    iso_res = client.get(f"/api/applications/{app_id}", headers=_auth_header(cust2_token))
    assert iso_res.status_code == 403

    # Customer 1 CANNOT approve their own application
    self_approve = client.patch(
        f"/api/applications/{app_id}/status",
        headers=_auth_header(cust1_token),
        json={"status": "approved", "note": "Self approve attempt"},
    )
    assert self_approve.status_code == 403

    # Loan officer CANNOT disburse a loan
    off_disb = client.patch(
        f"/api/applications/{app_id}/status",
        headers=_auth_header(officer_token),
        json={"status": "disbursed", "note": "Officer disburse attempt"},
    )
    assert off_disb.status_code == 403

    # Admin CAN approve & disburse
    adm_disb = client.patch(
        f"/api/applications/{app_id}/status",
        headers=_auth_header(admin_token),
        json={"status": "disbursed", "note": "Approved and disbursed for test"},
    )
    assert adm_disb.status_code == 200
    assert adm_disb.json()["status"] == "disbursed"
    assert len(adm_disb.json()["status_history"]) == 2


def test_emi_calculation_and_zero_interest(client):
    # Standard 12% p.a. over 12 months on $12,000
    res = client.post(
        "/api/emi/calculate",
        json={"principal": 12000, "annual_interest_rate": 12, "tenure_months": 12},
    )
    assert res.status_code == 200
    body = res.json()
    assert float(body["monthly_emi"]) == 1066.19
    assert len(body["schedule"]) == 12
    assert float(body["schedule"][-1]["closing_balance"]) == 0.0
    total_principal = sum(float(r["principal_component"]) for r in body["schedule"])
    assert round(total_principal, 2) == 12000.00

    # Zero-interest loan
    zero_res = client.post(
        "/api/emi/calculate",
        json={"principal": 12000, "annual_interest_rate": 0, "tenure_months": 12},
    )
    assert zero_res.status_code == 200
    zero_body = zero_res.json()
    assert float(zero_body["monthly_emi"]) == 1000.0
    assert float(zero_body["total_interest"]) == 0.0
    assert float(zero_body["schedule"][-1]["closing_balance"]) == 0.0


def test_credit_risk_and_eligibility_engine(client, seeded_test_actors):
    cust1_token = _login(client, "cust1@test.ai", "Customer@1234")

    low_risk = client.post(
        "/api/credit-risk/assess",
        headers=_auth_header(cust1_token),
        json={
            "monthly_income": 12000,
            "monthly_expenses": 3000,
            "existing_emi": 200,
            "credit_score": 815,
            "requested_loan_amount": 10000,
            "loan_tenure": 24,
            "employment_duration": 84,
            "employment_type": "salaried",
        },
    )
    assert low_risk.status_code == 200
    lr = low_risk.json()
    assert lr["risk_category"] == "low"
    assert lr["default_probability"] < 0.20

    high_risk = client.post(
        "/api/credit-risk/assess",
        headers=_auth_header(cust1_token),
        json={
            "monthly_income": 2500,
            "monthly_expenses": 1800,
            "existing_emi": 1100,
            "credit_score": 460,
            "requested_loan_amount": 120000,
            "loan_tenure": 60,
            "employment_duration": 3,
            "employment_type": "freelancer",
        },
    )
    assert high_risk.status_code == 200
    hr = high_risk.json()
    assert hr["risk_category"] == "high"
    assert hr["default_probability"] > 0.50

    elig = client.post(
        "/api/eligibility/check",
        json={
            "monthly_income": 6000,
            "existing_monthly_emi": 1000,
            "monthly_expenses": 2000,
            "credit_score": 710,
            "employment_type": "salaried",
            "employment_duration_months": 36,
            "requested_loan_amount": 20000,
            "loan_tenure_months": 36,
            "interest_rate": 10.0,
        },
    )
    assert elig.status_code == 200
    eb = elig.json()
    assert float(eb["disposable_monthly_income"]) == 3000.0
    assert float(eb["estimated_emi"]) > 0
    assert "guaranteed" not in eb["disclaimer"].lower() or "not" in eb["disclaimer"].lower()


def test_repayment_processing_and_report_export(client, seeded_test_actors):
    cust1_token = _login(client, "cust1@test.ai", "Customer@1234")
    admin_token = _login(client, "admin@test.ai", "Admin@1234")
    product_id = seeded_test_actors["product"].id

    app_res = client.post(
        "/api/applications",
        headers=_auth_header(cust1_token),
        json={
            "loan_product_id": product_id,
            "applicant_name": "Customer One",
            "applicant_email": "cust1@test.ai",
            "applicant_phone": "+1-555-0001",
            "age": 32,
            "employment_type": "salaried",
            "residential_status": "owned",
            "monthly_income": 8000,
            "monthly_expenses": 2500,
            "existing_monthly_emi": 200,
            "employment_duration_months": 60,
            "credit_score": 775,
            "requested_amount": 12000,
            "requested_tenure_months": 12,
            "interest_rate": 12.0,
            "purpose": "Equipment purchase",
        },
    )
    app_id = app_res.json()["id"]

    client.patch(
        f"/api/applications/{app_id}/status",
        headers=_auth_header(admin_token),
        json={"status": "disbursed", "note": "Disburse for repayment test"},
    )

    loans_res = client.get("/api/loans", headers=_auth_header(cust1_token))
    assert loans_res.status_code == 200
    loan = loans_res.json()[0]
    initial_principal = Decimal(str(loan["outstanding_principal"]))
    emi_amt = loan["monthly_emi"]

    rep_res = client.post(
        "/api/repayments",
        headers=_auth_header(cust1_token),
        json={"loan_id": loan["id"], "amount_paid": emi_amt, "payment_method": "simulated_ach"},
    )
    assert rep_res.status_code == 201, rep_res.text
    rep = rep_res.json()
    assert Decimal(str(rep["principal_paid"])) > 0

    loan_after = client.get(f"/api/loans/{loan['id']}", headers=_auth_header(cust1_token)).json()
    assert Decimal(str(loan_after["outstanding_principal"])) < initial_principal

    # Dashboard & Report exports (PDF, CSV, XLSX)
    dash_sum = client.get("/api/dashboard/summary", headers=_auth_header(admin_token))
    assert dash_sum.status_code == 200
    assert dash_sum.json()["total_applications"] == 1

    for fmt, ctype in [("pdf", "application/pdf"), ("csv", "text/csv"), ("xlsx", "spreadsheetml")]:
        exp = client.get(
            f"/api/reports/export?report_type=monthly_applications&format={fmt}",
            headers=_auth_header(admin_token),
        )
        assert exp.status_code == 200
        assert ctype in exp.headers["content-type"]
        assert len(exp.content) > 50


def test_render_database_url_normalization():
    from app.core.config import Settings

    s1 = Settings(DATABASE_URL="postgres://user:pass@host:5432/db")
    assert s1.effective_database_url == "postgresql+psycopg2://user:pass@host:5432/db"

    s2 = Settings(DATABASE_URL="postgresql://user:pass@host:5432/db")
    assert s2.effective_database_url == "postgresql+psycopg2://user:pass@host:5432/db"


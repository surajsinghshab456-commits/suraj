from __future__ import annotations

import os
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

os.environ.setdefault("ENVIRONMENT", "test")
os.environ.setdefault("AUTO_SEED_ON_EMPTY", "false")

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.database import Base, get_db  # noqa: E402
from app.core.security import auth_rate_limiter, hash_password  # noqa: E402
from app.main import app  # noqa: E402
from app.models import CustomerProfile, LoanProduct, User  # noqa: E402
from decimal import Decimal  # noqa: E402


SQLALCHEMY_DATABASE_URL = "sqlite://"

engine = create_engine(
    SQLALCHEMY_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


@pytest.fixture()
def db_session():
    Base.metadata.create_all(bind=engine)
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()
        Base.metadata.drop_all(bind=engine)


@pytest.fixture()
def client(db_session):
    auth_rate_limiter.reset()

    def override_get_db():
        try:
            yield db_session
        finally:
            pass

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


@pytest.fixture()
def seeded_test_actors(db_session):
    admin = User(
        email="admin@test.ai",
        full_name="Test Admin",
        password_hash=hash_password("Admin@1234"),
        role="admin",
        is_active=True,
    )
    officer = User(
        email="officer@test.ai",
        full_name="Test Officer",
        password_hash=hash_password("Officer@1234"),
        role="loan_officer",
        is_active=True,
    )
    cust1 = User(
        email="cust1@test.ai",
        full_name="Customer One",
        password_hash=hash_password("Customer@1234"),
        role="customer",
        is_active=True,
    )
    cust2 = User(
        email="cust2@test.ai",
        full_name="Customer Two",
        password_hash=hash_password("Customer@1234"),
        role="customer",
        is_active=True,
    )
    db_session.add_all([admin, officer, cust1, cust2])
    db_session.flush()

    db_session.add_all(
        [
            CustomerProfile(user_id=cust1.id, credit_score=740, monthly_income=Decimal("7000.00")),
            CustomerProfile(user_id=cust2.id, credit_score=650, monthly_income=Decimal("4500.00")),
        ]
    )

    product = LoanProduct(
        name="Test Personal Loan",
        loan_type="personal",
        min_amount=Decimal("1000.00"),
        max_amount=Decimal("50000.00"),
        min_interest_rate=Decimal("5.00"),
        max_interest_rate=Decimal("20.00"),
        min_tenure_months=6,
        max_tenure_months=60,
        description="Test product",
        is_active=True,
    )
    db_session.add(product)
    db_session.commit()

    return {
        "admin": admin,
        "officer": officer,
        "cust1": cust1,
        "cust2": cust2,
        "product": product,
    }

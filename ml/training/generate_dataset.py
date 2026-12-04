"""
Synthetic Credit Risk Dataset Generator for LoanWise AI.

Generates an educational synthetic dataset modeling plausible relationships
between borrower financial attributes and loan default outcomes.
Protected characteristics (race, gender, religion, caste) are strictly excluded.

DISCLAIMER: Synthetic data is for educational and demonstration purposes only
and cannot establish real-world creditworthiness or replace regulated underwriting.
"""

from __future__ import annotations

import csv
from pathlib import Path
from typing import Any, List, Tuple

import numpy as np


EMPLOYMENT_TYPES = [
    "salaried",
    "self_employed",
    "business_owner",
    "freelancer",
    "student",
]

COLUMNS = [
    "monthly_income",
    "monthly_expenses",
    "existing_emi",
    "credit_score",
    "requested_loan_amount",
    "loan_tenure",
    "employment_duration",
    "debt_to_income_ratio",
    "loan_to_income_ratio",
    "employment_type",
    "defaulted",
]


def generate_synthetic_rows(n_samples: int = 3000, seed: int = 42) -> List[List[Any]]:
    """Generate synthetic borrower records with realistic financial correlations."""
    rng = np.random.default_rng(seed)

    employment_type = rng.choice(
        EMPLOYMENT_TYPES,
        size=n_samples,
        p=[0.50, 0.20, 0.15, 0.10, 0.05],
    )

    base_income = np.where(
        employment_type == "business_owner",
        rng.lognormal(mean=8.9, sigma=0.45, size=n_samples),
        np.where(
            employment_type == "salaried",
            rng.lognormal(mean=8.6, sigma=0.40, size=n_samples),
            np.where(
                employment_type == "student",
                rng.lognormal(mean=7.4, sigma=0.35, size=n_samples),
                rng.lognormal(mean=8.4, sigma=0.48, size=n_samples),
            ),
        ),
    )
    monthly_income = np.clip(np.round(base_income, 2), 1000.0, 45000.0)

    expense_ratio = np.clip(rng.normal(0.42, 0.12, size=n_samples), 0.18, 0.85)
    monthly_expenses = np.round(monthly_income * expense_ratio, 2)

    has_existing_debt = rng.random(size=n_samples) < 0.65
    existing_dti = np.where(
        has_existing_debt,
        np.clip(rng.beta(2.0, 5.5, size=n_samples) * 0.65, 0.02, 0.58),
        0.0,
    )
    existing_emi = np.round(monthly_income * existing_dti, 2)

    employment_duration = np.where(
        employment_type == "student",
        rng.integers(0, 24, size=n_samples),
        np.clip(rng.gamma(shape=2.5, scale=22.0, size=n_samples).astype(int), 1, 360),
    ).astype(float)

    raw_score = (
        670
        + 0.35 * np.minimum(employment_duration, 120)
        - 210 * existing_dti
        - 90 * np.maximum(expense_ratio - 0.5, 0)
        + rng.normal(0, 62, size=n_samples)
    )
    credit_score = np.clip(np.round(raw_score), 320, 850).astype(float)

    loan_tenure = rng.choice(
        [12, 24, 36, 48, 60, 84, 120, 180, 240],
        size=n_samples,
        p=[0.08, 0.12, 0.18, 0.15, 0.20, 0.10, 0.08, 0.05, 0.04],
    ).astype(float)
    income_multiplier = np.clip(rng.lognormal(mean=1.1, sigma=0.65, size=n_samples), 0.4, 10.0)
    requested_loan_amount = np.clip(
        np.round(monthly_income * 12 * (income_multiplier / 3.0), -2), 1500.0, 500000.0
    )

    debt_to_income_ratio = existing_emi / monthly_income
    loan_to_income_ratio = requested_loan_amount / (monthly_income * 12.0)
    expense_to_income_ratio = monthly_expenses / monthly_income

    r = 0.10 / 12.0
    approx_new_emi = (
        requested_loan_amount * r * ((1 + r) ** loan_tenure) / (((1 + r) ** loan_tenure) - 1)
    )
    total_debt_burden_ratio = (existing_emi + approx_new_emi) / monthly_income

    emp_risk_map = {
        "salaried": -0.25,
        "business_owner": 0.10,
        "self_employed": 0.15,
        "freelancer": 0.30,
        "student": 0.45,
    }
    emp_offset = np.array([emp_risk_map[e] for e in employment_type])

    logit = (
        -1.35
        + 3.10 * (debt_to_income_ratio - 0.18)
        + 0.72 * (loan_to_income_ratio - 1.50)
        + 2.40 * np.maximum(total_debt_burden_ratio - 0.45, 0.0)
        + 1.65 * np.maximum(expense_to_income_ratio - 0.55, 0.0)
        - 0.0135 * (credit_score - 650)
        - 0.008 * np.minimum(employment_duration, 120)
        + emp_offset
        + rng.normal(0, 0.45, size=n_samples)
    )
    prob_default = 1.0 / (1.0 + np.exp(-logit))
    defaulted = (rng.random(size=n_samples) < prob_default).astype(int)

    # Inject small percentage (~1.5%) of missing values so imputer is genuinely exercised
    for arr in (monthly_expenses, employment_duration, credit_score):
        mask = rng.random(size=n_samples) < 0.015
        arr[mask] = np.nan

    rows: List[List[Any]] = []
    for i in range(n_samples):
        rows.append(
            [
                float(monthly_income[i]),
                "" if np.isnan(monthly_expenses[i]) else float(monthly_expenses[i]),
                float(existing_emi[i]),
                "" if np.isnan(credit_score[i]) else int(credit_score[i]),
                float(requested_loan_amount[i]),
                int(loan_tenure[i]),
                "" if np.isnan(employment_duration[i]) else int(employment_duration[i]),
                round(float(debt_to_income_ratio[i]), 4),
                round(float(loan_to_income_ratio[i]), 4),
                str(employment_type[i]),
                int(defaulted[i]),
            ]
        )
    return rows


def main() -> None:
    out_dir = Path(__file__).resolve().parent.parent / "data"
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / "synthetic_credit_data.csv"

    rows = generate_synthetic_rows()
    with out_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(COLUMNS)
        writer.writerows(rows)

    default_rate = sum(r[-1] for r in rows) / len(rows)
    print(f"Generated {len(rows)} synthetic records at {out_path} (default rate: {default_rate:.2%})")


if __name__ == "__main__":
    main()

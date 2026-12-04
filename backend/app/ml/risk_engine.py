from __future__ import annotations

import json
import sys
from decimal import Decimal
from pathlib import Path
from typing import Any, Dict, List, Optional

import joblib
import numpy as np

from app.core.config import BASE_DIR, PROJECT_ROOT, get_settings
from app.schemas.schemas import ContributingFactor, CreditRiskAssessmentOut


class CreditRiskEngine:
    """Loads and serves the trained Scikit-learn credit risk pipeline."""

    def __init__(self) -> None:
        self._pipeline = None
        self._metadata: Optional[Dict[str, Any]] = None

    @staticmethod
    def _resolve_asset_paths() -> tuple[Path, Path]:
        settings = get_settings()
        model_candidates = [
            Path(settings.ML_MODEL_PATH),
            BASE_DIR / "ml_assets" / "credit_risk_model.joblib",
            PROJECT_ROOT / "ml" / "models" / "credit_risk_model.joblib",
        ]
        meta_candidates = [
            Path(settings.ML_METADATA_PATH),
            BASE_DIR / "ml_assets" / "model_metrics.json",
            PROJECT_ROOT / "ml" / "evaluation" / "model_metrics.json",
        ]
        model_path = next((p for p in model_candidates if p.exists()), model_candidates[1])
        meta_path = next((p for p in meta_candidates if p.exists()), meta_candidates[1])
        return model_path, meta_path

    def _bootstrap_fallback_model(self, model_path: Path, meta_path: Path) -> None:
        """Train a clean synthetic model if deployed without the external ml/ folder."""
        from sklearn.compose import ColumnTransformer
        from sklearn.ensemble import RandomForestClassifier
        from sklearn.impute import SimpleImputer
        from sklearn.pipeline import Pipeline
        from sklearn.preprocessing import OneHotEncoder, StandardScaler

        rng = np.random.default_rng(42)
        n = 1500
        emp_types = rng.choice(
            ["salaried", "self_employed", "business_owner", "freelancer", "student"],
            size=n,
            p=[0.5, 0.2, 0.15, 0.1, 0.05],
        )
        income = np.clip(rng.lognormal(8.6, 0.45, size=n), 1200.0, 40000.0)
        expenses = np.round(income * np.clip(rng.normal(0.42, 0.12, size=n), 0.18, 0.85), 2)
        existing_emi = np.round(income * np.clip(rng.beta(2.0, 5.5, size=n) * 0.6, 0.0, 0.55), 2)
        emp_dur = np.clip(rng.gamma(2.5, 22.0, size=n).astype(int), 1, 360).astype(float)
        dti = existing_emi / income
        score = np.clip(np.round(670 + 0.35 * np.minimum(emp_dur, 120) - 210 * dti + rng.normal(0, 60, n)), 320, 850)
        tenure = rng.choice([12, 24, 36, 48, 60, 120], size=n).astype(float)
        loan_amt = np.clip(np.round(income * 12 * rng.uniform(0.2, 3.0, size=n), -2), 1500.0, 400000.0)
        lti = loan_amt / (income * 12.0)

        logit = -1.35 + 3.1 * (dti - 0.18) + 0.72 * (lti - 1.5) - 0.0135 * (score - 650) + rng.normal(0, 0.45, n)
        y = (rng.random(n) < (1.0 / (1.0 + np.exp(-logit)))).astype(int)

        X = np.column_stack([income, expenses, existing_emi, score, loan_amt, tenure, emp_dur, dti, lti, emp_types]).astype(object)
        pre = ColumnTransformer(
            transformers=[
                ("num", Pipeline([("imputer", SimpleImputer(strategy="median")), ("scaler", StandardScaler())]), list(range(9))),
                ("cat", Pipeline([("imputer", SimpleImputer(strategy="most_frequent")), ("onehot", OneHotEncoder(handle_unknown="ignore"))]), [9]),
            ]
        )
        pipe = Pipeline([("preprocessor", pre), ("classifier", RandomForestClassifier(n_estimators=120, max_depth=10, random_state=42))])
        pipe.fit(X, y)

        meta = {
            "selected_model": "random_forest",
            "dataset_size": n,
            "limitations": [
                "Trained exclusively on synthetic data; cannot establish real-world creditworthiness.",
                "Excludes protected attributes by design.",
            ],
        }
        try:
            model_path.parent.mkdir(parents=True, exist_ok=True)
            meta_path.parent.mkdir(parents=True, exist_ok=True)
            joblib.dump(pipe, model_path)
            meta_path.write_text(json.dumps(meta, indent=2), encoding="utf-8")
        except OSError:
            tmp_dir = Path("/tmp/loanwise_ml")
            tmp_dir.mkdir(parents=True, exist_ok=True)
            joblib.dump(pipe, tmp_dir / "credit_risk_model.joblib")
            (tmp_dir / "model_metrics.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")

        self._pipeline = pipe
        self._metadata = meta

    def _ensure_loaded(self) -> None:
        model_path, meta_path = self._resolve_asset_paths()

        if not model_path.exists():
            training_dir = PROJECT_ROOT / "ml" / "training"
            if (training_dir / "train_model.py").exists():
                if str(training_dir) not in sys.path:
                    sys.path.insert(0, str(training_dir))
                from train_model import train_and_evaluate  # type: ignore

                train_and_evaluate()
                model_path, meta_path = self._resolve_asset_paths()
            else:
                self._bootstrap_fallback_model(model_path, meta_path)

        if self._pipeline is None:
            try:
                self._pipeline = joblib.load(model_path)
            except Exception:
                # Re-train cleanly if pickled under a different Python/sklearn/numpy version (e.g. Render Linux)
                training_dir = PROJECT_ROOT / "ml" / "training"
                if (training_dir / "train_model.py").exists():
                    if str(training_dir) not in sys.path:
                        sys.path.insert(0, str(training_dir))
                    from train_model import train_and_evaluate  # type: ignore

                    train_and_evaluate()
                    model_path, meta_path = self._resolve_asset_paths()
                    self._pipeline = joblib.load(model_path)
                else:
                    self._bootstrap_fallback_model(model_path, meta_path)

        if self._pipeline is not None and hasattr(self._pipeline, "named_steps"):
            clf = self._pipeline.named_steps.get("classifier")
            if clf is not None and hasattr(clf, "n_jobs"):
                clf.n_jobs = 1

        if self._metadata is None and meta_path.exists():
            self._metadata = json.loads(meta_path.read_text(encoding="utf-8"))

    def get_metadata(self) -> Dict[str, Any]:
        self._ensure_loaded()
        return self._metadata or {}

    @staticmethod
    def categorize_risk(probability: float) -> str:
        # Configurable educational demonstration thresholds
        if probability < 0.20:
            return "low"
        if probability <= 0.50:
            return "medium"
        return "high"

    def assess(
        self,
        *,
        monthly_income: Decimal | float,
        monthly_expenses: Decimal | float,
        existing_emi: Decimal | float,
        credit_score: int,
        requested_loan_amount: Decimal | float,
        loan_tenure: int,
        employment_duration: int,
        employment_type: str,
        application_id: Optional[int] = None,
    ) -> CreditRiskAssessmentOut:
        self._ensure_loaded()

        income_f = max(float(monthly_income), 1.0)
        expenses_f = max(float(monthly_expenses), 0.0)
        existing_emi_f = max(float(existing_emi), 0.0)
        loan_amt_f = max(float(requested_loan_amount), 1.0)
        tenure_i = max(int(loan_tenure), 1)
        emp_dur_i = max(int(employment_duration), 0)

        dti = existing_emi_f / income_f
        lti = loan_amt_f / (income_f * 12.0)
        expense_ratio = expenses_f / income_f

        # Feature order matches NUMERIC_FEATURES + CATEGORICAL_FEATURES in train_model.py
        row = np.array(
            [
                [
                    income_f,
                    expenses_f,
                    existing_emi_f,
                    float(credit_score),
                    loan_amt_f,
                    float(tenure_i),
                    float(emp_dur_i),
                    round(dti, 4),
                    round(lti, 4),
                    employment_type,
                ]
            ],
            dtype=object,
        )

        prob = float(self._pipeline.predict_proba(row)[0, 1])
        prob = round(min(max(prob, 0.001), 0.999), 4)
        risk_category = self.categorize_risk(prob)

        factors = self._explain_factors(
            credit_score=int(credit_score),
            dti=dti,
            lti=lti,
            expense_ratio=expense_ratio,
            emp_dur=emp_dur_i,
            employment_type=employment_type,
            monthly_income=income_f,
            existing_emi=existing_emi_f,
            monthly_expenses=expenses_f,
        )

        explanation = self._build_explanation(prob, risk_category, factors)
        actions = self._suggested_actions(risk_category, dti, lti, credit_score, emp_dur_i)

        model_name = (self._metadata or {}).get("selected_model", "scikit_learn_classifier")

        return CreditRiskAssessmentOut(
            application_id=application_id,
            default_probability=prob,
            risk_category=risk_category,  # type: ignore[arg-type]
            debt_to_income_ratio=Decimal(f"{dti:.4f}"),
            loan_to_income_ratio=Decimal(f"{lti:.4f}"),
            model_name=model_name,
            contributing_factors=factors,
            risk_explanation=explanation,
            suggested_actions=actions,
        )

    @staticmethod
    def _explain_factors(
        *,
        credit_score: int,
        dti: float,
        lti: float,
        expense_ratio: float,
        emp_dur: int,
        employment_type: str,
        monthly_income: float,
        existing_emi: float,
        monthly_expenses: float,
    ) -> List[ContributingFactor]:
        factors: List[ContributingFactor] = []

        if credit_score >= 740:
            factors.append(
                ContributingFactor(
                    factor="Credit Score",
                    impact="reduces_risk",
                    detail=f"Strong credit score ({credit_score}) indicates consistent historical payment behavior.",
                    weight=0.30,
                )
            )
        elif credit_score >= 650:
            factors.append(
                ContributingFactor(
                    factor="Credit Score",
                    impact="neutral",
                    detail=f"Moderate credit score ({credit_score}) falls near standard review benchmarks.",
                    weight=0.18,
                )
            )
        else:
            factors.append(
                ContributingFactor(
                    factor="Credit Score",
                    impact="increases_risk",
                    detail=f"Below-benchmark credit score ({credit_score}) elevates estimated default probability.",
                    weight=0.34,
                )
            )

        if dti > 0.35:
            factors.append(
                ContributingFactor(
                    factor="Debt-to-Income Ratio",
                    impact="increases_risk",
                    detail=f"The applicant has a high existing debt burden (DTI {dti:.1%}).",
                    weight=0.26,
                )
            )
        elif dti > 0.15:
            factors.append(
                ContributingFactor(
                    factor="Debt-to-Income Ratio",
                    impact="neutral",
                    detail=f"Existing monthly debt obligations consume {dti:.1%} of gross monthly income.",
                    weight=0.14,
                )
            )
        else:
            factors.append(
                ContributingFactor(
                    factor="Debt-to-Income Ratio",
                    impact="reduces_risk",
                    detail=f"Low existing debt-to-income ratio ({dti:.1%}) leaves stronger servicing capacity.",
                    weight=0.20,
                )
            )

        if lti > 3.5:
            factors.append(
                ContributingFactor(
                    factor="Loan-to-Income Ratio",
                    impact="increases_risk",
                    detail=f"The requested loan amount is large relative to annual income ({lti:.2f}x annual income).",
                    weight=0.24,
                )
            )
        elif lti <= 1.5:
            factors.append(
                ContributingFactor(
                    factor="Loan-to-Income Ratio",
                    impact="reduces_risk",
                    detail=f"Conservative loan-to-income multiple ({lti:.2f}x annual income).",
                    weight=0.16,
                )
            )
        else:
            factors.append(
                ContributingFactor(
                    factor="Loan-to-Income Ratio",
                    impact="neutral",
                    detail=f"Requested loan represents {lti:.2f}x annual income.",
                    weight=0.12,
                )
            )

        disposable = monthly_income - monthly_expenses - existing_emi
        if disposable < monthly_income * 0.20 or expense_ratio > 0.60:
            factors.append(
                ContributingFactor(
                    factor="Disposable Income Margin",
                    impact="increases_risk",
                    detail="Monthly expenses and existing obligations leave limited disposable income buffer.",
                    weight=0.16,
                )
            )
        else:
            factors.append(
                ContributingFactor(
                    factor="Disposable Income Margin",
                    impact="reduces_risk",
                    detail=f"Healthy pre-loan disposable income (${disposable:,.2f}/mo, {1 - expense_ratio - dti:.1%} margin).",
                    weight=0.14,
                )
            )

        if emp_dur < 12 or employment_type in ("freelancer", "student"):
            factors.append(
                ContributingFactor(
                    factor="Employment Stability",
                    impact="increases_risk",
                    detail=f"Short tenure ({emp_dur} months) or variable income profile ({employment_type.replace('_', ' ')}).",
                    weight=0.14,
                )
            )
        elif emp_dur >= 36 and employment_type == "salaried":
            factors.append(
                ContributingFactor(
                    factor="Employment Stability",
                    impact="reduces_risk",
                    detail=f"Established salaried tenure ({emp_dur} months) supports income continuity.",
                    weight=0.14,
                )
            )

        factors.sort(key=lambda f: f.weight, reverse=True)
        return factors

    @staticmethod
    def _build_explanation(prob: float, category: str, factors: List[ContributingFactor]) -> str:
        top_risk = [f.detail for f in factors if f.impact == "increases_risk"]
        top_strength = [f.detail for f in factors if f.impact == "reduces_risk"]
        parts = [
            f"Estimated default probability is {prob:.1%}, classified as {category.upper()} RISK "
            "(under educational demonstration thresholds)."
        ]
        if top_risk:
            parts.append("Key risk drivers: " + " ".join(top_risk[:2]))
        if top_strength:
            parts.append("Mitigating strengths: " + " ".join(top_strength[:2]))
        parts.append(
            "Note: This synthetic ML assessment is decision-support only and must not be used for automated lending decisions."
        )
        return " ".join(parts)

    @staticmethod
    def _suggested_actions(
        category: str, dti: float, lti: float, credit_score: int, emp_dur: int
    ) -> List[str]:
        actions: List[str] = []
        if category == "high":
            actions.append("Escalate to senior loan officer for manual underwriting review.")
        elif category == "medium":
            actions.append("Conduct standard manual affordability and income verification.")
        else:
            actions.append("Proceed with routine document verification checklist.")

        if dti > 0.35:
            actions.append("Verify all existing debt statements and evaluate debt consolidation options.")
        if lti > 3.5:
            actions.append("Assess collateral coverage, guarantor support, or reduced principal / extended tenure.")
        if credit_score < 640:
            actions.append("Request detailed credit bureau report and explanation for past delinquencies.")
        if emp_dur < 12:
            actions.append("Request additional income documentation (bank statements or tax returns).")
        return actions


risk_engine = CreditRiskEngine()

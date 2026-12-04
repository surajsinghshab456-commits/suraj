"""
Credit Risk Model Training & Evaluation Pipeline for LoanWise AI.

Compares Logistic Regression, Random Forest, and Gradient Boosting classifiers
using stratified train/test splitting, preprocessing pipelines (imputation,
one-hot encoding, scaling), and standard classification metrics.

Serializes the best model pipeline with Joblib and exports evaluation metrics.
"""

from __future__ import annotations

import csv
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, List, Tuple

import joblib
import numpy as np
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import GradientBoostingClassifier, RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from generate_dataset import COLUMNS, generate_synthetic_rows


NUMERIC_FEATURES = [
    "monthly_income",
    "monthly_expenses",
    "existing_emi",
    "credit_score",
    "requested_loan_amount",
    "loan_tenure",
    "employment_duration",
    "debt_to_income_ratio",
    "loan_to_income_ratio",
]

CATEGORICAL_FEATURES = ["employment_type"]

NUMERIC_INDICES = list(range(len(NUMERIC_FEATURES)))
CATEGORICAL_INDICES = [len(NUMERIC_FEATURES)]


def load_dataset(csv_path: Path) -> Tuple[np.ndarray, np.ndarray]:
    if not csv_path.exists():
        csv_path.parent.mkdir(parents=True, exist_ok=True)
        rows = generate_synthetic_rows()
        with csv_path.open("w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(COLUMNS)
            writer.writerows(rows)

    X_rows: List[List[Any]] = []
    y_rows: List[int] = []
    with csv_path.open("r", newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            feats: List[Any] = []
            for col in NUMERIC_FEATURES:
                val = row[col].strip()
                feats.append(np.nan if val == "" else float(val))
            feats.append(row["employment_type"].strip())
            X_rows.append(feats)
            y_rows.append(int(float(row["defaulted"])))

    return np.array(X_rows, dtype=object), np.array(y_rows, dtype=int)


def build_preprocessor() -> ColumnTransformer:
    numeric_transformer = Pipeline(
        steps=[
            ("imputer", SimpleImputer(strategy="median")),
            ("scaler", StandardScaler()),
        ]
    )
    categorical_transformer = Pipeline(
        steps=[
            ("imputer", SimpleImputer(strategy="most_frequent")),
            ("onehot", OneHotEncoder(handle_unknown="ignore")),
        ]
    )
    return ColumnTransformer(
        transformers=[
            ("num", numeric_transformer, NUMERIC_INDICES),
            ("cat", categorical_transformer, CATEGORICAL_INDICES),
        ]
    )


def evaluate_model(model: Pipeline, X_test: np.ndarray, y_test: np.ndarray) -> dict[str, Any]:
    y_pred = model.predict(X_test)
    y_prob = model.predict_proba(X_test)[:, 1]
    cm = confusion_matrix(y_test, y_pred)
    return {
        "accuracy": round(float(accuracy_score(y_test, y_pred)), 4),
        "precision": round(float(precision_score(y_test, y_pred, zero_division=0)), 4),
        "recall": round(float(recall_score(y_test, y_pred, zero_division=0)), 4),
        "f1_score": round(float(f1_score(y_test, y_pred, zero_division=0)), 4),
        "roc_auc": round(float(roc_auc_score(y_test, y_prob)), 4),
        "confusion_matrix": {
            "tn": int(cm[0, 0]),
            "fp": int(cm[0, 1]),
            "fn": int(cm[1, 0]),
            "tp": int(cm[1, 1]),
        },
    }


def extract_feature_importances(pipeline: Pipeline) -> list[dict[str, Any]]:
    preprocessor: ColumnTransformer = pipeline.named_steps["preprocessor"]
    classifier = pipeline.named_steps["classifier"]

    feature_names = list(NUMERIC_FEATURES)
    cat_encoder: OneHotEncoder = (
        preprocessor.named_transformers_["cat"].named_steps["onehot"]
    )
    feature_names.extend(list(cat_encoder.get_feature_names_out(CATEGORICAL_FEATURES)))

    if hasattr(classifier, "feature_importances_"):
        raw_weights = classifier.feature_importances_
    elif hasattr(classifier, "coef_"):
        raw_weights = np.abs(classifier.coef_[0])
    else:
        raw_weights = np.zeros(len(feature_names))

    total = float(np.sum(raw_weights)) or 1.0
    items = [
        {
            "feature": str(name),
            "importance": round(float(weight / total), 4),
        }
        for name, weight in zip(feature_names, raw_weights)
    ]
    items.sort(key=lambda x: x["importance"], reverse=True)
    return items


def train_and_evaluate() -> dict[str, Any]:
    ml_root = Path(__file__).resolve().parent.parent
    data_path = ml_root / "data" / "synthetic_credit_data.csv"
    models_dir = ml_root / "models"
    eval_dir = ml_root / "evaluation"
    models_dir.mkdir(parents=True, exist_ok=True)
    eval_dir.mkdir(parents=True, exist_ok=True)

    X, y = load_dataset(data_path)

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.20, random_state=42, stratify=y
    )

    candidates = {
        "logistic_regression": LogisticRegression(max_iter=1000, random_state=42),
        "random_forest": RandomForestClassifier(
            n_estimators=200, max_depth=10, min_samples_leaf=5, random_state=42, n_jobs=-1
        ),
        "gradient_boosting": GradientBoostingClassifier(
            n_estimators=150, learning_rate=0.06, max_depth=3, random_state=42
        ),
    }

    comparison: dict[str, dict[str, Any]] = {}
    trained_pipelines: dict[str, Pipeline] = {}

    for name, clf in candidates.items():
        pipe = Pipeline(
            steps=[
                ("preprocessor", build_preprocessor()),
                ("classifier", clf),
            ]
        )
        pipe.fit(X_train, y_train)
        metrics = evaluate_model(pipe, X_test, y_test)
        comparison[name] = metrics
        trained_pipelines[name] = pipe
        print(
            f"[{name}] ROC-AUC={metrics['roc_auc']:.4f} "
            f"F1={metrics['f1_score']:.4f} Precision={metrics['precision']:.4f} Recall={metrics['recall']:.4f}"
        )

    best_name = max(
        comparison.keys(),
        key=lambda k: (comparison[k]["roc_auc"], comparison[k]["f1_score"]),
    )
    best_pipeline = trained_pipelines[best_name]
    feature_importances = extract_feature_importances(best_pipeline)

    model_path = models_dir / "credit_risk_model.joblib"
    joblib.dump(best_pipeline, model_path)

    metadata = {
        "selected_model": best_name,
        "trained_at": datetime.now(timezone.utc).isoformat(),
        "dataset_size": int(len(y)),
        "train_size": int(len(y_train)),
        "test_size": int(len(y_test)),
        "default_rate": round(float(np.mean(y)), 4),
        "features": {
            "numeric": NUMERIC_FEATURES,
            "categorical": CATEGORICAL_FEATURES,
        },
        "risk_thresholds": {
            "low_max": 0.20,
            "medium_max": 0.50,
            "note": "Educational demonstration thresholds, not industry-approved lending standards.",
        },
        "model_comparison": comparison,
        "selected_metrics": comparison[best_name],
        "feature_importances": feature_importances,
        "limitations": [
            "Trained exclusively on synthetic data; cannot establish real-world creditworthiness.",
            "Does not incorporate macroeconomic shocks, verified bureau tradelines, or collateral valuations.",
            "Excludes protected attributes (religion, caste, race, gender) by design.",
            "Intended only as decision-support for manual officer review; never for automated lending decisions.",
        ],
    }

    metrics_path = eval_dir / "model_metrics.json"
    metrics_path.write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    print(f"Selected best model: {best_name}. Saved model to {model_path} and metrics to {metrics_path}")
    return metadata


if __name__ == "__main__":
    train_and_evaluate()

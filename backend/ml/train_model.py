from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Any

import joblib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import GradientBoostingRegressor, RandomForestClassifier, RandomForestRegressor
from sklearn.impute import SimpleImputer
from sklearn.inspection import permutation_importance
from sklearn.linear_model import Ridge
from sklearn.metrics import accuracy_score, mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from app.database import get_connection, init_db
from app.ml_service import (
    ALL_FEATURES,
    CATEGORICAL_FEATURES,
    FEATURE_LABELS,
    NUMERIC_FEATURES,
    clear_model_cache,
    get_artifact_path,
    predict_student_performance,
    save_prediction_for_student,
)
from ml.generate_demo_data import seed_demo_students


def _build_preprocessor() -> ColumnTransformer:
    """Create preprocessing transformer for numeric and categorical student features."""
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
            ("num", numeric_transformer, NUMERIC_FEATURES),
            ("cat", categorical_transformer, CATEGORICAL_FEATURES),
        ]
    )


def _extract_feature_importances(
    pipeline: Pipeline,
    X_test: pd.DataFrame,
    y_test: pd.Series,
) -> list[dict[str, Any]]:
    """Compute model-agnostic permutation importances directly across the 12 input features."""
    perm = permutation_importance(
        pipeline,
        X_test,
        y_test,
        n_repeats=10,
        random_state=42,
        n_jobs=1,
    )
    raw = np.maximum(0.0, perm.importances_mean)
    total = float(np.sum(raw)) or 1.0
    normalized = [
        {
            "feature": feat,
            "label": FEATURE_LABELS[feat],
            "importance": round((float(val) / total) * 100.0, 2),
        }
        for feat, val in zip(ALL_FEATURES, raw)
    ]
    normalized.sort(key=lambda item: item["importance"], reverse=True)
    return normalized


def train_and_save_model(refresh_all_predictions: bool = True) -> dict[str, Any]:
    """Train regression and pass-probability models on SQLite student data and persist artifacts."""
    init_db()
    with get_connection() as conn:
        df = pd.read_sql_query(
            "SELECT * FROM students WHERE actual_final_score IS NOT NULL",
            conn,
        )

    if len(df) < 40:
        seed_demo_students(reset=True)
        with get_connection() as conn:
            df = pd.read_sql_query(
                "SELECT * FROM students WHERE actual_final_score IS NOT NULL",
                conn,
            )

    X = df[ALL_FEATURES].copy()
    y_score = df["actual_final_score"].astype(float)
    y_pass = (y_score >= 50.0).astype(int)

    stratify_target = y_pass if y_pass.nunique() > 1 and y_pass.value_counts().min() >= 2 else None
    X_train, X_test, y_train, y_test, y_pass_train, y_pass_test = train_test_split(
        X,
        y_score,
        y_pass,
        test_size=0.2,
        random_state=42,
        stratify=stratify_target,
    )

    candidates = {
        "GradientBoostingRegressor": GradientBoostingRegressor(
            n_estimators=180,
            learning_rate=0.06,
            max_depth=4,
            random_state=42,
        ),
        "RandomForestRegressor": RandomForestRegressor(
            n_estimators=220,
            max_depth=12,
            random_state=42,
        ),
        "Ridge": Ridge(alpha=1.0),
    }

    best_name = ""
    best_pipeline: Pipeline | None = None
    best_r2 = -float("inf")
    best_rmse = 0.0
    best_mae = 0.0

    for name, estimator in candidates.items():
        pipe = Pipeline(
            steps=[
                ("preprocessor", _build_preprocessor()),
                ("model", estimator),
            ]
        )
        pipe.fit(X_train, y_train)
        preds = np.clip(pipe.predict(X_test), 0.0, 100.0)
        r2 = float(r2_score(y_test, preds))
        rmse = float(np.sqrt(mean_squared_error(y_test, preds)))
        mae = float(mean_absolute_error(y_test, preds))
        if r2 > best_r2:
            best_r2 = r2
            best_rmse = rmse
            best_mae = mae
            best_name = name
            best_pipeline = pipe

    assert best_pipeline is not None

    clf_pipeline = Pipeline(
        steps=[
            ("preprocessor", _build_preprocessor()),
            ("model", RandomForestClassifier(n_estimators=220, max_depth=10, random_state=42)),
        ]
    )
    clf_pipeline.fit(X_train, y_pass_train)
    pass_preds = clf_pipeline.predict(X_test)
    clf_acc = float(accuracy_score(y_pass_test, pass_preds))

    feature_importances = _extract_feature_importances(best_pipeline, X_test, y_test)
    feature_baselines: dict[str, Any] = {}
    for feat in NUMERIC_FEATURES:
        feature_baselines[feat] = float(X[feat].median())
    for feat in CATEGORICAL_FEATURES:
        feature_baselines[feat] = str(X[feat].mode().iloc[0])

    trained_at = datetime.now(timezone.utc).isoformat()
    model_version = f"v{datetime.now(timezone.utc).strftime('%Y%m%d.%H%M%S')}"

    bundle = {
        "regressor": best_pipeline,
        "classifier": clf_pipeline,
        "model_name": best_name,
        "model_version": model_version,
        "r2_score": round(best_r2, 4),
        "rmse": round(best_rmse, 2),
        "mae": round(best_mae, 2),
        "classification_accuracy": round(clf_acc * 100.0, 2),
        "training_samples": int(len(df)),
        "feature_importances": feature_importances,
        "feature_baselines": feature_baselines,
        "trained_at": trained_at,
    }

    artifact_path = get_artifact_path(for_write=True)
    artifact_path.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(bundle, artifact_path)

    metadata_path = artifact_path.parent / "metadata.json"
    metadata_payload = {
        k: v
        for k, v in bundle.items()
        if k not in ("regressor", "classifier")
    }
    metadata_path.write_text(json.dumps(metadata_payload, indent=2), encoding="utf-8")

    with get_connection() as conn:
        conn.execute(
            """
            INSERT INTO model_metrics (
                model_name, model_version, r2_score, rmse, mae,
                classification_accuracy, training_samples,
                feature_importances_json, trained_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                bundle["model_name"],
                bundle["model_version"],
                bundle["r2_score"],
                bundle["rmse"],
                bundle["mae"],
                bundle["classification_accuracy"],
                bundle["training_samples"],
                json.dumps(bundle["feature_importances"]),
                bundle["trained_at"],
            ),
        )

    clear_model_cache()

    if refresh_all_predictions:
        refresh_student_predictions()

    return metadata_payload


def refresh_student_predictions() -> int:
    """Compute and store fresh predictions for all students in SQLite."""
    with get_connection() as conn:
        conn.execute("DELETE FROM predictions")
        rows = conn.execute("SELECT * FROM students").fetchall()
        for row in rows:
            pred = predict_student_performance(dict(row))
            save_prediction_for_student(int(row["id"]), pred, conn=conn)
        return len(rows)


if __name__ == "__main__":
    meta = train_and_save_model(refresh_all_predictions=True)
    print(json.dumps(meta, indent=2))

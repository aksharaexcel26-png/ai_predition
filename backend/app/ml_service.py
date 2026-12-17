from __future__ import annotations

import json
import os
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np

from app.database import ARTIFACTS_DIR, get_connection, is_vercel_env

NUMERIC_FEATURES = [
    "attendance_rate",
    "study_hours_per_week",
    "previous_score",
    "assignment_completion",
    "midterm_score",
    "sleep_hours",
    "extracurricular_hours",
    "tutoring_support",
    "internet_access",
]

CATEGORICAL_FEATURES = [
    "grade_level",
    "gender",
    "parental_involvement",
]

CATEGORICAL_CATEGORIES: dict[str, list[str]] = {
    "grade_level": ["Grade 10", "Grade 11", "Grade 12"],
    "gender": ["Female", "Male", "Non-Binary"],
    "parental_involvement": ["Low", "Medium", "High"],
}

ALL_FEATURES = NUMERIC_FEATURES + CATEGORICAL_FEATURES

FEATURE_LABELS = {
    "attendance_rate": "Attendance Rate",
    "study_hours_per_week": "Weekly Study Hours",
    "previous_score": "Previous Score",
    "assignment_completion": "Assignment Completion",
    "midterm_score": "Midterm Exam Score",
    "sleep_hours": "Daily Sleep Hours",
    "extracurricular_hours": "Extracurricular Hours",
    "tutoring_support": "Tutoring Support",
    "internet_access": "Home Internet Access",
    "grade_level": "Grade Level",
    "gender": "Gender",
    "parental_involvement": "Parental Involvement",
}

EXPLAINABLE_NUMERIC_FEATURES = [
    "midterm_score",
    "previous_score",
    "attendance_rate",
    "assignment_completion",
    "study_hours_per_week",
    "sleep_hours",
    "tutoring_support",
    "internet_access",
    "extracurricular_hours",
]


def get_artifact_path(for_write: bool = False) -> Path:
    """Resolve the ML model JSON artifact path, using /tmp for writes on Vercel."""
    override = os.environ.get("STUDENT_PERF_MODEL_PATH")
    if override:
        return Path(override)

    bundled = ARTIFACTS_DIR / "student_model.json"
    if is_vercel_env():
        runtime_model = Path(tempfile.gettempdir()) / "edupredict_data" / "student_model.json"
        if for_write:
            return runtime_model
        if runtime_model.is_file():
            return runtime_model
        if bundled.is_file():
            return bundled
        return runtime_model

    return bundled


_CACHED_BUNDLE: dict[str, Any] | None = None
_CACHED_MTIME: float | None = None


def clear_model_cache() -> None:
    """Clear the in-memory model cache so newly trained artifacts are reloaded."""
    global _CACHED_BUNDLE, _CACHED_MTIME
    _CACHED_BUNDLE = None
    _CACHED_MTIME = None


def load_model_bundle() -> dict[str, Any]:
    """Load the serialized JSON ML model bundle from disk, training if missing."""
    global _CACHED_BUNDLE, _CACHED_MTIME
    artifact_path = get_artifact_path()
    if not artifact_path.exists():
        from ml.train_model import train_and_save_model

        train_and_save_model()

    mtime = artifact_path.stat().st_mtime
    if _CACHED_BUNDLE is None or _CACHED_MTIME != mtime:
        _CACHED_BUNDLE = json.loads(artifact_path.read_text(encoding="utf-8"))
        _CACHED_MTIME = mtime
    return _CACHED_BUNDLE


def encode_feature_matrix(
    rows: list[dict[str, Any]],
    means: list[float],
    stds: list[float],
) -> np.ndarray:
    """Transform student dicts into a standardized design matrix with intercept column."""
    n = len(rows)
    num_cols = len(NUMERIC_FEATURES)
    cat_cols = sum(len(CATEGORICAL_CATEGORIES[f]) for f in CATEGORICAL_FEATURES)
    X = np.zeros((n, 1 + num_cols + cat_cols), dtype=float)
    X[:, 0] = 1.0  # bias/intercept

    for i, row in enumerate(rows):
        for j, feat in enumerate(NUMERIC_FEATURES):
            val = float(row[feat])
            scale = stds[j] if stds[j] > 1e-8 else 1.0
            X[i, 1 + j] = (val - means[j]) / scale

        offset = 1 + num_cols
        for feat in CATEGORICAL_FEATURES:
            val_str = str(row.get(feat, ""))
            cats = CATEGORICAL_CATEGORIES[feat]
            if val_str in cats:
                X[i, offset + cats.index(val_str)] = 1.0
            offset += len(cats)

    return X


def predict_batch_scores(bundle: dict[str, Any], rows: list[dict[str, Any]]) -> np.ndarray:
    """Predict raw regression scores for a batch of student feature dicts."""
    X = encode_feature_matrix(rows, bundle["scaler_means"], bundle["scaler_stds"])
    weights = np.asarray(bundle["regressor_weights"], dtype=float)
    return X @ weights


def predict_batch_pass_probs(bundle: dict[str, Any], rows: list[dict[str, Any]]) -> np.ndarray:
    """Predict pass probabilities (0..100%) for a batch of student feature dicts."""
    X = encode_feature_matrix(rows, bundle["scaler_means"], bundle["scaler_stds"])
    weights = np.asarray(bundle["classifier_weights"], dtype=float)
    logits = np.clip(X @ weights, -30.0, 30.0)
    probs = 1.0 / (1.0 + np.exp(-logits))
    return probs * 100.0


def classify_performance(predicted_score: float, pass_probability: float) -> tuple[str, str]:
    """Map predicted score and pass probability to risk level and performance tier."""
    if predicted_score < 55.0 or pass_probability < 60.0:
        risk_level = "High Risk"
    elif predicted_score < 72.0:
        risk_level = "Moderate Risk"
    else:
        risk_level = "Low Risk"

    if predicted_score >= 85.0:
        tier = "Excellent"
    elif predicted_score >= 72.0:
        tier = "Good"
    elif predicted_score >= 55.0:
        tier = "Average"
    else:
        tier = "At Risk"

    return risk_level, tier


def _to_feature_row(student_data: dict[str, Any]) -> dict[str, Any]:
    """Normalize incoming dict into the exact feature schema expected by the model."""
    return {
        "attendance_rate": float(student_data["attendance_rate"]),
        "study_hours_per_week": float(student_data["study_hours_per_week"]),
        "previous_score": float(student_data["previous_score"]),
        "assignment_completion": float(student_data["assignment_completion"]),
        "midterm_score": float(student_data["midterm_score"]),
        "sleep_hours": float(student_data["sleep_hours"]),
        "extracurricular_hours": float(student_data["extracurricular_hours"]),
        "tutoring_support": int(bool(student_data.get("tutoring_support", 0))),
        "internet_access": int(bool(student_data.get("internet_access", 1))),
        "grade_level": str(student_data["grade_level"]),
        "gender": str(student_data["gender"]),
        "parental_involvement": str(student_data["parental_involvement"]),
    }


def _compute_local_factors(
    bundle: dict[str, Any],
    row: dict[str, Any],
    base_pred: float,
) -> list[dict[str, Any]]:
    """Estimate each feature's score contribution relative to the training cohort median."""
    baselines: dict[str, Any] = bundle["feature_baselines"]

    counterfactual_rows = []
    tested_features = []
    for feat in EXPLAINABLE_NUMERIC_FEATURES:
        cf = dict(row)
        cf[feat] = baselines[feat]
        counterfactual_rows.append(cf)
        tested_features.append(feat)

    cf_preds = predict_batch_scores(bundle, counterfactual_rows)

    factors = []
    for feat, cf_pred in zip(tested_features, cf_preds):
        impact = round(float(base_pred - cf_pred), 2)
        if abs(impact) < 0.1:
            direction = "neutral"
        elif impact > 0:
            direction = "positive"
        else:
            direction = "negative"

        val = row[feat]
        if feat in ("tutoring_support", "internet_access"):
            display_val = "Yes" if val else "No"
        elif feat in ("attendance_rate", "assignment_completion"):
            display_val = f"{val:.1f}%"
        elif feat in ("study_hours_per_week", "sleep_hours", "extracurricular_hours"):
            display_val = f"{val:.1f} hrs"
        else:
            display_val = f"{val:.1f}"

        factors.append(
            {
                "feature": feat,
                "label": FEATURE_LABELS[feat],
                "value": display_val,
                "impact": impact,
                "direction": direction,
            }
        )

    factors.sort(key=lambda item: abs(item["impact"]), reverse=True)
    return factors[:5]


def _compute_recommendations(
    bundle: dict[str, Any],
    row: dict[str, Any],
    base_pred: float,
) -> list[dict[str, Any]]:
    """Simulate actionable habit changes with the ML model to suggest high-impact steps."""
    candidates: list[tuple[str, dict[str, Any], str]] = []

    if row["attendance_rate"] < 90.0:
        target = min(95.0, round(max(row["attendance_rate"] + 12.0, 88.0), 1))
        cf = dict(row, attendance_rate=target)
        candidates.append(
            (
                "attendance_rate",
                cf,
                f"Raise attendance from {row['attendance_rate']:.0f}% to {target:.0f}%",
            )
        )

    if row["study_hours_per_week"] < 18.0:
        target = min(22.0, round(row["study_hours_per_week"] + 5.0, 1))
        cf = dict(row, study_hours_per_week=target)
        candidates.append(
            (
                "study_hours_per_week",
                cf,
                f"Increase weekly study time from {row['study_hours_per_week']:.1f}h to {target:.1f}h",
            )
        )

    if row["assignment_completion"] < 90.0:
        target = min(95.0, round(max(row["assignment_completion"] + 15.0, 90.0), 1))
        cf = dict(row, assignment_completion=target)
        candidates.append(
            (
                "assignment_completion",
                cf,
                f"Boost assignment completion from {row['assignment_completion']:.0f}% to {target:.0f}%",
            )
        )

    if row["sleep_hours"] < 6.8 or row["sleep_hours"] > 9.0:
        cf = dict(row, sleep_hours=7.5)
        candidates.append(
            (
                "sleep_hours",
                cf,
                f"Stabilize sleep schedule closer to 7.5 hrs/night (currently {row['sleep_hours']:.1f}h)",
            )
        )

    if row["tutoring_support"] == 0:
        cf = dict(row, tutoring_support=1)
        candidates.append(
            (
                "tutoring_support",
                cf,
                "Enroll in weekly academic tutoring / peer study sessions",
            )
        )

    if not candidates:
        return [
            {
                "feature": "consistency",
                "title": "Maintain current study habits and exam preparation routine",
                "estimated_gain": 0.0,
            }
        ]

    cf_preds = predict_batch_scores(bundle, [c[1] for c in candidates])

    recs = []
    for (feat, _, title), new_pred in zip(candidates, cf_preds):
        gain = round(float(max(0.0, min(100.0, new_pred) - base_pred)), 1)
        if gain >= 0.4:
            recs.append(
                {
                    "feature": feat,
                    "title": title,
                    "estimated_gain": gain,
                }
            )

    recs.sort(key=lambda item: item["estimated_gain"], reverse=True)
    if not recs:
        recs.append(
            {
                "feature": "consistency",
                "title": "Keep consistent attendance and review midterm weak topics",
                "estimated_gain": 0.5,
            }
        )
    return recs[:4]


def predict_student_performance(student_data: dict[str, Any]) -> dict[str, Any]:
    """Run ML inference, risk categorization, local explanations, and recommendations."""
    bundle = load_model_bundle()
    row = _to_feature_row(student_data)

    raw_score = float(predict_batch_scores(bundle, [row])[0])
    predicted_score = round(max(0.0, min(100.0, raw_score)), 1)

    pass_prob_raw = float(predict_batch_pass_probs(bundle, [row])[0])
    pass_probability = round(max(0.0, min(100.0, pass_prob_raw)), 1)

    risk_level, performance_tier = classify_performance(predicted_score, pass_probability)
    top_factors = _compute_local_factors(bundle, row, raw_score)
    recommendations = _compute_recommendations(bundle, row, raw_score)

    return {
        "predicted_score": predicted_score,
        "pass_probability": pass_probability,
        "risk_level": risk_level,
        "performance_tier": performance_tier,
        "top_factors": top_factors,
        "recommendations": recommendations,
        "model_version": bundle["model_version"],
    }


def save_prediction_for_student(student_id: int, prediction: dict[str, Any], conn=None) -> int:
    """Persist a prediction record linked to a student in SQLite."""
    now = datetime.now(timezone.utc).isoformat()
    params = (
        student_id,
        prediction["predicted_score"],
        prediction["pass_probability"],
        prediction["risk_level"],
        prediction["performance_tier"],
        json.dumps(prediction["top_factors"]),
        json.dumps(prediction["recommendations"]),
        prediction["model_version"],
        now,
    )
    sql = """
        INSERT INTO predictions (
            student_id, predicted_score, pass_probability, risk_level,
            performance_tier, top_factors_json, recommendations_json,
            model_version, created_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    """
    if conn is not None:
        cur = conn.execute(sql, params)
        return int(cur.lastrowid)

    with get_connection() as local_conn:
        cur = local_conn.execute(sql, params)
        return int(cur.lastrowid)

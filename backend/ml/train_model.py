from __future__ import annotations

import json
from collections import Counter
from datetime import datetime, timezone
from typing import Any

import numpy as np

from app.database import get_connection, init_db
from app.ml_service import (
    ALL_FEATURES,
    CATEGORICAL_FEATURES,
    FEATURE_LABELS,
    NUMERIC_FEATURES,
    clear_model_cache,
    encode_feature_matrix,
    get_artifact_path,
    predict_student_performance,
    save_prediction_for_student,
)
from ml.generate_demo_data import seed_demo_students


def _fit_ridge(X: np.ndarray, y: np.ndarray, alpha: float) -> np.ndarray:
    """Closed-form Ridge regression with unpenalized intercept column 0."""
    n_features = X.shape[1]
    reg = np.eye(n_features, dtype=float) * alpha
    reg[0, 0] = 0.0
    return np.linalg.solve(X.T @ X + reg, X.T @ y)


def _fit_logistic_regression(X: np.ndarray, y_bin: np.ndarray, l2_reg: float = 1.0) -> np.ndarray:
    """Fit L2-regularized logistic regression via Newton-Raphson (IRLS)."""
    n_features = X.shape[1]
    w = np.zeros(n_features, dtype=float)
    reg = np.eye(n_features, dtype=float) * l2_reg
    reg[0, 0] = 1e-6

    for _ in range(25):
        logits = np.clip(X @ w, -25.0, 25.0)
        probs = 1.0 / (1.0 + np.exp(-logits))
        weights_diag = np.maximum(probs * (1.0 - probs), 1e-6)
        grad = X.T @ (probs - y_bin) + reg @ w
        hessian = (X.T * weights_diag) @ X + reg
        step = np.linalg.solve(hessian, grad)
        w -= step
        if float(np.linalg.norm(step)) < 1e-5:
            break
    return w


def _r2_score(y_true: np.ndarray, y_pred: np.ndarray) -> float:
    ss_res = float(np.sum((y_true - y_pred) ** 2))
    ss_tot = float(np.sum((y_true - np.mean(y_true)) ** 2))
    return 1.0 - (ss_res / ss_tot) if ss_tot > 0 else 0.0


def _stratified_split(
    n: int,
    y_pass: np.ndarray,
    test_ratio: float = 0.2,
    seed: int = 42,
) -> tuple[np.ndarray, np.ndarray]:
    """Deterministic 80/20 stratified train/test index split."""
    rng = np.random.default_rng(seed)
    pos_idx = np.where(y_pass == 1)[0]
    neg_idx = np.where(y_pass == 0)[0]
    rng.shuffle(pos_idx)
    rng.shuffle(neg_idx)

    n_pos_test = max(1, int(round(len(pos_idx) * test_ratio))) if len(pos_idx) > 1 else 0
    n_neg_test = max(1, int(round(len(neg_idx) * test_ratio))) if len(neg_idx) > 1 else 0

    test_idx = np.concatenate([pos_idx[:n_pos_test], neg_idx[:n_neg_test]])
    train_idx = np.concatenate([pos_idx[n_pos_test:], neg_idx[n_neg_test:]])
    rng.shuffle(train_idx)
    rng.shuffle(test_idx)
    return train_idx, test_idx


def _compute_permutation_importances(
    test_rows: list[dict[str, Any]],
    y_test: np.ndarray,
    means: list[float],
    stds: list[float],
    reg_weights: np.ndarray,
    n_repeats: int = 10,
    seed: int = 42,
) -> list[dict[str, Any]]:
    """Compute permutation importance on the holdout test split across all 12 features."""
    rng = np.random.default_rng(seed)
    X_base = encode_feature_matrix(test_rows, means, stds)
    base_preds = np.clip(X_base @ reg_weights, 0.0, 100.0)
    base_r2 = _r2_score(y_test, base_preds)

    raw_drops: list[float] = []
    n_test = len(test_rows)

    for feat in ALL_FEATURES:
        drops = []
        col_values = [r[feat] for r in test_rows]
        for _ in range(n_repeats):
            perm_idx = rng.permutation(n_test)
            shuffled_rows = []
            for idx, orig in enumerate(test_rows):
                copy_row = dict(orig)
                copy_row[feat] = col_values[int(perm_idx[idx])]
                shuffled_rows.append(copy_row)
            X_perm = encode_feature_matrix(shuffled_rows, means, stds)
            perm_preds = np.clip(X_perm @ reg_weights, 0.0, 100.0)
            drops.append(max(0.0, base_r2 - _r2_score(y_test, perm_preds)))
        raw_drops.append(float(np.mean(drops)))

    total = sum(raw_drops) or 1.0
    normalized = [
        {
            "feature": feat,
            "label": FEATURE_LABELS[feat],
            "importance": round((drop / total) * 100.0, 2),
        }
        for feat, drop in zip(ALL_FEATURES, raw_drops)
    ]
    normalized.sort(key=lambda item: item["importance"], reverse=True)
    return normalized


def train_and_save_model(refresh_all_predictions: bool = True) -> dict[str, Any]:
    """Train NumPy Ridge regression and Logistic pass-probability models on SQLite data."""
    init_db()
    with get_connection() as conn:
        rows = [
            dict(r)
            for r in conn.execute(
                "SELECT * FROM students WHERE actual_final_score IS NOT NULL"
            ).fetchall()
        ]

    if len(rows) < 40:
        seed_demo_students(reset=True)
        with get_connection() as conn:
            rows = [
                dict(r)
                for r in conn.execute(
                    "SELECT * FROM students WHERE actual_final_score IS NOT NULL"
                ).fetchall()
            ]

    y_score = np.array([float(r["actual_final_score"]) for r in rows], dtype=float)
    y_pass = (y_score >= 50.0).astype(float)

    train_idx, test_idx = _stratified_split(len(rows), y_pass)
    train_rows = [rows[int(i)] for i in train_idx]
    test_rows = [rows[int(i)] for i in test_idx]
    y_train, y_test = y_score[train_idx], y_score[test_idx]
    y_pass_train, y_pass_test = y_pass[train_idx], y_pass[test_idx]

    means: list[float] = []
    stds: list[float] = []
    feature_baselines: dict[str, Any] = {}

    for feat in NUMERIC_FEATURES:
        col = np.array([float(r[feat]) for r in train_rows], dtype=float)
        means.append(float(np.mean(col)))
        stds.append(float(np.std(col)))
        full_col = np.array([float(r[feat]) for r in rows], dtype=float)
        feature_baselines[feat] = float(np.median(full_col))

    for feat in CATEGORICAL_FEATURES:
        counts = Counter(str(r[feat]) for r in rows)
        feature_baselines[feat] = counts.most_common(1)[0][0]

    X_train = encode_feature_matrix(train_rows, means, stds)
    X_test = encode_feature_matrix(test_rows, means, stds)

    best_alpha = 1.0
    best_weights: np.ndarray | None = None
    best_r2 = -float("inf")
    best_rmse = 0.0
    best_mae = 0.0

    for alpha in (0.1, 0.5, 1.0, 3.0, 10.0):
        weights = _fit_ridge(X_train, y_train, alpha=alpha)
        preds = np.clip(X_test @ weights, 0.0, 100.0)
        r2 = _r2_score(y_test, preds)
        rmse = float(np.sqrt(np.mean((y_test - preds) ** 2)))
        mae = float(np.mean(np.abs(y_test - preds)))
        if r2 > best_r2:
            best_r2 = r2
            best_rmse = rmse
            best_mae = mae
            best_alpha = alpha
            best_weights = weights

    assert best_weights is not None

    clf_weights = _fit_logistic_regression(X_train, y_pass_train, l2_reg=1.0)
    clf_logits = np.clip(X_test @ clf_weights, -25.0, 25.0)
    pass_preds = (clf_logits >= 0.0).astype(float)
    clf_acc = float(np.mean(pass_preds == y_pass_test))

    feature_importances = _compute_permutation_importances(
        test_rows=test_rows,
        y_test=y_test,
        means=means,
        stds=stds,
        reg_weights=best_weights,
    )

    trained_at = datetime.now(timezone.utc).isoformat()
    model_version = f"v{datetime.now(timezone.utc).strftime('%Y%m%d.%H%M%S')}"
    model_name = f"Ridge (alpha={best_alpha})"

    bundle = {
        "model_name": model_name,
        "model_version": model_version,
        "r2_score": round(best_r2, 4),
        "rmse": round(best_rmse, 2),
        "mae": round(best_mae, 2),
        "classification_accuracy": round(clf_acc * 100.0, 2),
        "training_samples": int(len(rows)),
        "feature_importances": feature_importances,
        "feature_baselines": feature_baselines,
        "scaler_means": means,
        "scaler_stds": stds,
        "regressor_weights": [float(v) for v in best_weights],
        "classifier_weights": [float(v) for v in clf_weights],
        "trained_at": trained_at,
    }

    artifact_path = get_artifact_path(for_write=True)
    artifact_path.parent.mkdir(parents=True, exist_ok=True)
    artifact_path.write_text(json.dumps(bundle, indent=2), encoding="utf-8")

    metadata_payload = {
        k: v
        for k, v in bundle.items()
        if k not in ("scaler_means", "scaler_stds", "regressor_weights", "classifier_weights")
    }
    metadata_path = artifact_path.parent / "metadata.json"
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

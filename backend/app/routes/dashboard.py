from __future__ import annotations

import json
from typing import Any

from fastapi import APIRouter

from app.database import get_connection
from app.ml_service import load_model_bundle
from app.routes.students import LATEST_PREDICTION_CTE

router = APIRouter(prefix="/api/dashboard", tags=["dashboard"])


@router.get("/summary")
def get_dashboard_summary() -> dict[str, Any]:
    """Return aggregate analytics, distributions, scatter samples, and model metrics."""
    with get_connection() as conn:
        kpi_row = conn.execute(
            f"""
            {LATEST_PREDICTION_CTE}
            SELECT
                COUNT(s.id) AS total_students,
                ROUND(AVG(lp.predicted_score), 1) AS avg_predicted_score,
                ROUND(AVG(s.attendance_rate), 1) AS avg_attendance,
                ROUND(AVG(s.study_hours_per_week), 1) AS avg_study_hours,
                SUM(CASE WHEN lp.risk_level = 'High Risk' THEN 1 ELSE 0 END) AS at_risk_count,
                SUM(CASE WHEN lp.predicted_score >= 50.0 THEN 1 ELSE 0 END) AS predicted_pass_count,
                SUM(CASE WHEN lp.performance_tier = 'Excellent' THEN 1 ELSE 0 END) AS excellent_count
            FROM students s
            LEFT JOIN latest_predictions lp ON lp.student_id = s.id
            """
        ).fetchone()

        total_students = int(kpi_row["total_students"] or 0)
        pass_rate = (
            round((int(kpi_row["predicted_pass_count"] or 0) / total_students) * 100.0, 1)
            if total_students > 0
            else 0.0
        )

        dist_row = conn.execute(
            f"""
            {LATEST_PREDICTION_CTE}
            SELECT
                SUM(CASE WHEN lp.predicted_score < 40 THEN 1 ELSE 0 END) AS b_0_39,
                SUM(CASE WHEN lp.predicted_score >= 40 AND lp.predicted_score < 55 THEN 1 ELSE 0 END) AS b_40_54,
                SUM(CASE WHEN lp.predicted_score >= 55 AND lp.predicted_score < 70 THEN 1 ELSE 0 END) AS b_55_69,
                SUM(CASE WHEN lp.predicted_score >= 70 AND lp.predicted_score < 85 THEN 1 ELSE 0 END) AS b_70_84,
                SUM(CASE WHEN lp.predicted_score >= 85 THEN 1 ELSE 0 END) AS b_85_100
            FROM students s
            INNER JOIN latest_predictions lp ON lp.student_id = s.id
            """
        ).fetchone()

        score_distribution = [
            {"range": "0-39", "count": int(dist_row["b_0_39"] or 0)},
            {"range": "40-54", "count": int(dist_row["b_40_54"] or 0)},
            {"range": "55-69", "count": int(dist_row["b_55_69"] or 0)},
            {"range": "70-84", "count": int(dist_row["b_70_84"] or 0)},
            {"range": "85-100", "count": int(dist_row["b_85_100"] or 0)},
        ]

        risk_rows = conn.execute(
            f"""
            {LATEST_PREDICTION_CTE}
            SELECT lp.risk_level, COUNT(*) AS count
            FROM latest_predictions lp
            GROUP BY lp.risk_level
            """
        ).fetchall()
        risk_map = {r["risk_level"]: int(r["count"]) for r in risk_rows}
        risk_breakdown = [
            {"risk_level": level, "count": risk_map.get(level, 0)}
            for level in ("Low Risk", "Moderate Risk", "High Risk")
        ]

        tier_rows = conn.execute(
            f"""
            {LATEST_PREDICTION_CTE}
            SELECT lp.performance_tier, COUNT(*) AS count
            FROM latest_predictions lp
            GROUP BY lp.performance_tier
            """
        ).fetchall()
        tier_map = {r["performance_tier"]: int(r["count"]) for r in tier_rows}
        tier_breakdown = [
            {"tier": tier, "count": tier_map.get(tier, 0)}
            for tier in ("Excellent", "Good", "Average", "At Risk")
        ]

        grade_rows = conn.execute(
            f"""
            {LATEST_PREDICTION_CTE}
            SELECT
                s.grade_level,
                COUNT(*) AS student_count,
                ROUND(AVG(lp.predicted_score), 1) AS avg_score,
                ROUND(AVG(s.attendance_rate), 1) AS avg_attendance
            FROM students s
            INNER JOIN latest_predictions lp ON lp.student_id = s.id
            GROUP BY s.grade_level
            ORDER BY s.grade_level ASC
            """
        ).fetchall()

        scatter_rows = conn.execute(
            f"""
            {LATEST_PREDICTION_CTE}
            SELECT
                s.id,
                s.student_code,
                s.full_name,
                s.attendance_rate,
                s.study_hours_per_week,
                lp.predicted_score,
                lp.risk_level
            FROM students s
            INNER JOIN latest_predictions lp ON lp.student_id = s.id
            ORDER BY s.id ASC
            LIMIT 160
            """
        ).fetchall()

        watchlist_rows = conn.execute(
            f"""
            {LATEST_PREDICTION_CTE}
            SELECT
                s.id,
                s.student_code,
                s.full_name,
                s.grade_level,
                s.attendance_rate,
                s.study_hours_per_week,
                s.midterm_score,
                lp.predicted_score,
                lp.pass_probability,
                lp.risk_level
            FROM students s
            INNER JOIN latest_predictions lp ON lp.student_id = s.id
            ORDER BY lp.predicted_score ASC
            LIMIT 6
            """
        ).fetchall()

        metrics_row = conn.execute(
            """
            SELECT * FROM model_metrics
            ORDER BY id DESC
            LIMIT 1
            """
        ).fetchone()

    if metrics_row:
        model_metrics = {
            "model_name": metrics_row["model_name"],
            "model_version": metrics_row["model_version"],
            "r2_score": metrics_row["r2_score"],
            "rmse": metrics_row["rmse"],
            "mae": metrics_row["mae"],
            "classification_accuracy": metrics_row["classification_accuracy"],
            "training_samples": metrics_row["training_samples"],
            "feature_importances": json.loads(metrics_row["feature_importances_json"]),
            "trained_at": metrics_row["trained_at"],
        }
    else:
        bundle = load_model_bundle()
        model_metrics = {
            "model_name": bundle["model_name"],
            "model_version": bundle["model_version"],
            "r2_score": bundle["r2_score"],
            "rmse": bundle["rmse"],
            "mae": bundle["mae"],
            "classification_accuracy": bundle["classification_accuracy"],
            "training_samples": bundle["training_samples"],
            "feature_importances": bundle["feature_importances"],
            "trained_at": bundle["trained_at"],
        }

    return {
        "kpis": {
            "total_students": total_students,
            "avg_predicted_score": float(kpi_row["avg_predicted_score"] or 0.0),
            "avg_attendance": float(kpi_row["avg_attendance"] or 0.0),
            "avg_study_hours": float(kpi_row["avg_study_hours"] or 0.0),
            "at_risk_count": int(kpi_row["at_risk_count"] or 0),
            "pass_rate_pct": pass_rate,
            "excellent_count": int(kpi_row["excellent_count"] or 0),
        },
        "score_distribution": score_distribution,
        "risk_breakdown": risk_breakdown,
        "tier_breakdown": tier_breakdown,
        "grade_averages": [dict(r) for r in grade_rows],
        "scatter_sample": [dict(r) for r in scatter_rows],
        "at_risk_watchlist": [dict(r) for r in watchlist_rows],
        "model_metrics": model_metrics,
    }

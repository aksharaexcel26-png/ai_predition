from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from fastapi import APIRouter

from app.database import get_connection
from app.ml_service import predict_student_performance, save_prediction_for_student
from app.routes.students import generate_next_student_code
from app.schemas import PredictRequest
from ml.generate_demo_data import seed_demo_students
from ml.train_model import refresh_student_predictions, train_and_save_model

router = APIRouter(prefix="/api", tags=["predictions"])


@router.post("/predict")
def run_live_prediction(payload: PredictRequest) -> dict[str, Any]:
    """Run live AI performance prediction and optionally persist as a new student."""
    feature_dict = payload.model_dump()
    prediction = predict_student_performance(feature_dict)

    saved_student = None
    if payload.save_as_student:
        now = datetime.now(timezone.utc).isoformat()
        full_name = (payload.full_name or "Simulated Student").strip()
        with get_connection() as conn:
            code = generate_next_student_code(conn)
            email = (
                payload.email.strip()
                if payload.email
                else f"{full_name.lower().replace(' ', '.')}.{code.lower()}@edupredict.demo"
            )
            cur = conn.execute(
                """
                INSERT INTO students (
                    student_code, full_name, email, gender, grade_level,
                    attendance_rate, study_hours_per_week, previous_score,
                    assignment_completion, midterm_score, sleep_hours,
                    extracurricular_hours, tutoring_support, internet_access,
                    parental_involvement, actual_final_score, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, NULL, ?, ?)
                """,
                (
                    code,
                    full_name,
                    email,
                    payload.gender,
                    payload.grade_level,
                    payload.attendance_rate,
                    payload.study_hours_per_week,
                    payload.previous_score,
                    payload.assignment_completion,
                    payload.midterm_score,
                    payload.sleep_hours,
                    payload.extracurricular_hours,
                    payload.tutoring_support,
                    payload.internet_access,
                    payload.parental_involvement,
                    now,
                    now,
                ),
            )
            student_id = int(cur.lastrowid)
            save_prediction_for_student(student_id, prediction, conn=conn)
            saved_student = {"id": student_id, "student_code": code, "full_name": full_name}

    return {
        **prediction,
        "saved_student": saved_student,
    }


@router.post("/model/retrain")
def retrain_model() -> dict[str, Any]:
    """Retrain ML models on the current SQLite dataset and refresh all predictions."""
    metadata = train_and_save_model(refresh_all_predictions=True)
    return {
        "status": "retrained",
        "metrics": metadata,
    }


@router.post("/demo/reset")
def reset_demo_data() -> dict[str, Any]:
    """Reset the SQLite database back to the clean 400-student demo dataset."""
    seeded = seed_demo_students(reset=True, n_students=400)
    refreshed = refresh_student_predictions()
    return {
        "status": "reset",
        "students_seeded": seeded,
        "predictions_refreshed": refreshed,
    }

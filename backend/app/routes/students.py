from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone
from typing import Any, Optional

from fastapi import APIRouter, HTTPException, Query, status

from app.database import get_connection
from app.ml_service import predict_student_performance, save_prediction_for_student
from app.schemas import StudentCreate, StudentUpdate

router = APIRouter(prefix="/api/students", tags=["students"])

LATEST_PREDICTION_CTE = """
WITH latest_predictions AS (
    SELECT p.*
    FROM predictions p
    INNER JOIN (
        SELECT student_id, MAX(id) AS max_id
        FROM predictions
        WHERE student_id IS NOT NULL
        GROUP BY student_id
    ) latest ON p.id = latest.max_id
)
"""

SORT_COLUMN_MAP = {
    "predicted_score": "COALESCE(lp.predicted_score, 0)",
    "attendance_rate": "s.attendance_rate",
    "study_hours_per_week": "s.study_hours_per_week",
    "full_name": "s.full_name",
    "created_at": "s.id",
}


def serialize_student_with_prediction(row: sqlite3.Row) -> dict[str, Any]:
    """Convert a joined student + latest_predictions SQLite row into an API dict."""
    top_factors = json.loads(row["top_factors_json"]) if row["top_factors_json"] else []
    recommendations = json.loads(row["recommendations_json"]) if row["recommendations_json"] else []
    return {
        "id": row["id"],
        "student_code": row["student_code"],
        "full_name": row["full_name"],
        "email": row["email"],
        "gender": row["gender"],
        "grade_level": row["grade_level"],
        "attendance_rate": row["attendance_rate"],
        "study_hours_per_week": row["study_hours_per_week"],
        "previous_score": row["previous_score"],
        "assignment_completion": row["assignment_completion"],
        "midterm_score": row["midterm_score"],
        "sleep_hours": row["sleep_hours"],
        "extracurricular_hours": row["extracurricular_hours"],
        "tutoring_support": row["tutoring_support"],
        "internet_access": row["internet_access"],
        "parental_involvement": row["parental_involvement"],
        "actual_final_score": row["actual_final_score"],
        "created_at": row["created_at"],
        "updated_at": row["updated_at"],
        "prediction": {
            "predicted_score": row["predicted_score"],
            "pass_probability": row["pass_probability"],
            "risk_level": row["risk_level"],
            "performance_tier": row["performance_tier"],
            "top_factors": top_factors,
            "recommendations": recommendations,
            "model_version": row["model_version"],
            "predicted_at": row["predicted_at"],
        }
        if row["predicted_score"] is not None
        else None,
    }


def generate_next_student_code(conn: sqlite3.Connection) -> str:
    """Generate the next sequential STU-XXXX code."""
    row = conn.execute("SELECT COALESCE(MAX(id), 0) + 1001 AS next_num FROM students").fetchone()
    next_num = int(row["next_num"])
    while True:
        code = f"STU-{next_num}"
        exists = conn.execute(
            "SELECT 1 FROM students WHERE student_code = ?",
            (code,),
        ).fetchone()
        if not exists:
            return code
        next_num += 1


def fetch_student_with_latest_prediction(conn: sqlite3.Connection, student_id: int) -> dict[str, Any] | None:
    """Fetch a single student joined with their latest prediction."""
    row = conn.execute(
        f"""
        {LATEST_PREDICTION_CTE}
        SELECT
            s.*,
            lp.predicted_score,
            lp.pass_probability,
            lp.risk_level,
            lp.performance_tier,
            lp.top_factors_json,
            lp.recommendations_json,
            lp.model_version,
            lp.created_at AS predicted_at
        FROM students s
        LEFT JOIN latest_predictions lp ON lp.student_id = s.id
        WHERE s.id = ?
        """,
        (student_id,),
    ).fetchone()
    return serialize_student_with_prediction(row) if row else None


@router.get("")
def list_students(
    q: Optional[str] = Query(None, description="Search by name, code, or email"),
    risk_level: Optional[str] = Query(None),
    grade_level: Optional[str] = Query(None),
    performance_tier: Optional[str] = Query(None),
    sort_by: str = Query("created_at"),
    sort_dir: str = Query("desc"),
    page: int = Query(1, ge=1),
    page_size: int = Query(15, ge=1, le=100),
) -> dict[str, Any]:
    """List students with filtering, sorting, pagination, and latest AI predictions."""
    clauses = []
    params: list[Any] = []

    if q and q.strip():
        like = f"%{q.strip()}%"
        clauses.append("(s.full_name LIKE ? OR s.student_code LIKE ? OR s.email LIKE ?)")
        params.extend([like, like, like])
    if risk_level and risk_level != "All":
        clauses.append("lp.risk_level = ?")
        params.append(risk_level)
    if grade_level and grade_level != "All":
        clauses.append("s.grade_level = ?")
        params.append(grade_level)
    if performance_tier and performance_tier != "All":
        clauses.append("lp.performance_tier = ?")
        params.append(performance_tier)

    where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    sort_col = SORT_COLUMN_MAP.get(sort_by, "s.id")
    direction = "ASC" if sort_dir.lower() == "asc" else "DESC"
    offset = (page - 1) * page_size

    with get_connection() as conn:
        total_row = conn.execute(
            f"""
            {LATEST_PREDICTION_CTE}
            SELECT COUNT(*) AS cnt
            FROM students s
            LEFT JOIN latest_predictions lp ON lp.student_id = s.id
            {where_sql}
            """,
            params,
        ).fetchone()
        total = int(total_row["cnt"])

        rows = conn.execute(
            f"""
            {LATEST_PREDICTION_CTE}
            SELECT
                s.*,
                lp.predicted_score,
                lp.pass_probability,
                lp.risk_level,
                lp.performance_tier,
                lp.top_factors_json,
                lp.recommendations_json,
                lp.model_version,
                lp.created_at AS predicted_at
            FROM students s
            LEFT JOIN latest_predictions lp ON lp.student_id = s.id
            {where_sql}
            ORDER BY {sort_col} {direction}, s.id DESC
            LIMIT ? OFFSET ?
            """,
            [*params, page_size, offset],
        ).fetchall()

    items = [serialize_student_with_prediction(r) for r in rows]
    total_pages = max(1, (total + page_size - 1) // page_size)
    return {
        "items": items,
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": total_pages,
    }


@router.get("/{student_id}")
def get_student(student_id: int) -> dict[str, Any]:
    """Get full student profile, latest prediction, and prediction history."""
    with get_connection() as conn:
        student = fetch_student_with_latest_prediction(conn, student_id)
        if not student:
            raise HTTPException(status_code=404, detail="Student not found")

        history_rows = conn.execute(
            """
            SELECT id, predicted_score, pass_probability, risk_level,
                   performance_tier, model_version, created_at
            FROM predictions
            WHERE student_id = ?
            ORDER BY id DESC
            LIMIT 15
            """,
            (student_id,),
        ).fetchall()

    student["prediction_history"] = [dict(r) for r in history_rows]
    return student


@router.post("", status_code=status.HTTP_201_CREATED)
def create_student(payload: StudentCreate) -> dict[str, Any]:
    """Create a new student record in SQLite and generate an AI prediction."""
    now = datetime.now(timezone.utc).isoformat()
    with get_connection() as conn:
        code = payload.student_code.strip() if payload.student_code else generate_next_student_code(conn)
        existing = conn.execute("SELECT 1 FROM students WHERE student_code = ?", (code,)).fetchone()
        if existing:
            raise HTTPException(status_code=409, detail=f"Student code '{code}' already exists")

        cur = conn.execute(
            """
            INSERT INTO students (
                student_code, full_name, email, gender, grade_level,
                attendance_rate, study_hours_per_week, previous_score,
                assignment_completion, midterm_score, sleep_hours,
                extracurricular_hours, tutoring_support, internet_access,
                parental_involvement, actual_final_score, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                code,
                payload.full_name.strip(),
                payload.email.strip(),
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
                payload.actual_final_score,
                now,
                now,
            ),
        )
        student_id = int(cur.lastrowid)
        prediction = predict_student_performance(payload.model_dump())
        save_prediction_for_student(student_id, prediction, conn=conn)
        created = fetch_student_with_latest_prediction(conn, student_id)
        assert created is not None
        return created


@router.put("/{student_id}")
def update_student(student_id: int, payload: StudentUpdate) -> dict[str, Any]:
    """Update a student record and record a fresh AI performance prediction."""
    updates = payload.model_dump(exclude_unset=True)
    if not updates:
        raise HTTPException(status_code=400, detail="No fields provided to update")

    with get_connection() as conn:
        existing = conn.execute("SELECT * FROM students WHERE id = ?", (student_id,)).fetchone()
        if not existing:
            raise HTTPException(status_code=404, detail="Student not found")

        merged = dict(existing)
        merged.update(updates)
        now = datetime.now(timezone.utc).isoformat()

        conn.execute(
            """
            UPDATE students SET
                full_name = ?,
                email = ?,
                gender = ?,
                grade_level = ?,
                attendance_rate = ?,
                study_hours_per_week = ?,
                previous_score = ?,
                assignment_completion = ?,
                midterm_score = ?,
                sleep_hours = ?,
                extracurricular_hours = ?,
                tutoring_support = ?,
                internet_access = ?,
                parental_involvement = ?,
                actual_final_score = ?,
                updated_at = ?
            WHERE id = ?
            """,
            (
                merged["full_name"],
                merged["email"],
                merged["gender"],
                merged["grade_level"],
                merged["attendance_rate"],
                merged["study_hours_per_week"],
                merged["previous_score"],
                merged["assignment_completion"],
                merged["midterm_score"],
                merged["sleep_hours"],
                merged["extracurricular_hours"],
                merged["tutoring_support"],
                merged["internet_access"],
                merged["parental_involvement"],
                merged["actual_final_score"],
                now,
                student_id,
            ),
        )

        prediction = predict_student_performance(merged)
        save_prediction_for_student(student_id, prediction, conn=conn)
        updated = fetch_student_with_latest_prediction(conn, student_id)
        assert updated is not None
        return updated


@router.delete("/{student_id}")
def delete_student(student_id: int) -> dict[str, Any]:
    """Delete a student record and its associated prediction history."""
    with get_connection() as conn:
        cur = conn.execute("DELETE FROM students WHERE id = ?", (student_id,))
        if cur.rowcount == 0:
            raise HTTPException(status_code=404, detail="Student not found")
    return {"deleted": True, "student_id": student_id}

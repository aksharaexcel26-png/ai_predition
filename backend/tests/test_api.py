from __future__ import annotations

import os
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))


@pytest.fixture(scope="module")
def client(tmp_path_factory):
    tmp_dir = tmp_path_factory.mktemp("student_perf_test")
    os.environ["STUDENT_PERF_DB_PATH"] = str(tmp_dir / "test_student_perf.db")
    os.environ["STUDENT_PERF_MODEL_PATH"] = str(tmp_dir / "test_model.joblib")

    from app.main import app
    from app.ml_service import clear_model_cache

    clear_model_cache()
    with TestClient(app) as test_client:
        yield test_client


def test_health_and_demo_seed(client: TestClient):
    res = client.get("/api/health")
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "ok"
    assert body["database"] == "sqlite"
    assert body["students_count"] == 400
    assert body["predictions_count"] == 400


def test_dashboard_summary(client: TestClient):
    res = client.get("/api/dashboard/summary")
    assert res.status_code == 200
    data = res.json()
    assert data["kpis"]["total_students"] == 400
    assert 0 < data["kpis"]["avg_predicted_score"] < 100
    assert data["model_metrics"]["r2_score"] > 0.85
    assert len(data["score_distribution"]) == 5
    assert len(data["risk_breakdown"]) == 3
    assert len(data["model_metrics"]["feature_importances"]) == 12


def test_live_prediction_and_save_student(client: TestClient):
    payload = {
        "grade_level": "Grade 11",
        "gender": "Female",
        "attendance_rate": 93.0,
        "study_hours_per_week": 19.0,
        "previous_score": 84.0,
        "assignment_completion": 92.0,
        "midterm_score": 86.0,
        "sleep_hours": 7.5,
        "extracurricular_hours": 4.0,
        "tutoring_support": 1,
        "internet_access": 1,
        "parental_involvement": "High",
        "full_name": "Test High Achiever",
        "save_as_student": True,
    }
    res = client.post("/api/predict", json=payload)
    assert res.status_code == 200
    data = res.json()
    assert data["predicted_score"] >= 75.0
    assert data["pass_probability"] >= 80.0
    assert data["risk_level"] == "Low Risk"
    assert len(data["top_factors"]) == 5
    assert data["saved_student"] is not None

    saved_id = data["saved_student"]["id"]
    detail_res = client.get(f"/api/students/{saved_id}")
    assert detail_res.status_code == 200
    assert detail_res.json()["full_name"] == "Test High Achiever"


def test_student_crud_lifecycle(client: TestClient):
    create_res = client.post(
        "/api/students",
        json={
            "full_name": "Jordan Rivera",
            "email": "jordan.rivera@edupredict.demo",
            "grade_level": "Grade 10",
            "gender": "Male",
            "attendance_rate": 62.0,
            "study_hours_per_week": 5.0,
            "previous_score": 45.0,
            "assignment_completion": 50.0,
            "midterm_score": 44.0,
            "sleep_hours": 5.5,
            "extracurricular_hours": 2.0,
            "tutoring_support": 0,
            "internet_access": 1,
            "parental_involvement": "Low",
        },
    )
    assert create_res.status_code == 201
    created = create_res.json()
    student_id = created["id"]
    assert created["prediction"]["risk_level"] == "High Risk"

    update_res = client.put(
        f"/api/students/{student_id}",
        json={
            "attendance_rate": 95.0,
            "study_hours_per_week": 20.0,
            "assignment_completion": 94.0,
            "midterm_score": 88.0,
            "tutoring_support": 1,
        },
    )
    assert update_res.status_code == 200
    updated = update_res.json()
    assert updated["prediction"]["predicted_score"] > created["prediction"]["predicted_score"]

    detail_res = client.get(f"/api/students/{student_id}")
    assert detail_res.status_code == 200
    assert len(detail_res.json()["prediction_history"]) == 2

    delete_res = client.delete(f"/api/students/{student_id}")
    assert delete_res.status_code == 200
    assert client.get(f"/api/students/{student_id}").status_code == 404


def test_retrain_endpoint(client: TestClient):
    res = client.post("/api/model/retrain")
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "retrained"
    assert body["metrics"]["r2_score"] > 0.85


def test_vercel_entrypoint_uses_tmp_db(monkeypatch, tmp_path):
    import tempfile

    monkeypatch.delenv("STUDENT_PERF_DB_PATH", raising=False)
    monkeypatch.delenv("STUDENT_PERF_MODEL_PATH", raising=False)
    monkeypatch.setenv("VERCEL", "1")
    monkeypatch.setattr(tempfile, "tempdir", str(tmp_path))

    root_dir = BACKEND_DIR.parent
    if str(root_dir) not in sys.path:
        sys.path.insert(0, str(root_dir))

    from app.database import get_db_path
    from app.ml_service import clear_model_cache

    clear_model_cache()
    db_path = get_db_path()
    assert str(tmp_path) in str(db_path)
    assert db_path.is_file()

    import api.index as vercel_entry

    with TestClient(vercel_entry.app) as v_client:
        health = v_client.get("/api/health")
        assert health.status_code == 200
        assert health.json()["students_count"] == 400


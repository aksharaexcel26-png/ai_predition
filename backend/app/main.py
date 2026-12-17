from __future__ import annotations

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.database import get_connection, init_db
from app.ml_service import get_artifact_path, load_model_bundle
from app.routes import dashboard, predict, students
from ml.generate_demo_data import seed_demo_students
from ml.train_model import refresh_student_predictions, train_and_save_model


def bootstrap_application() -> None:
    """Ensure SQLite schema, demo data, ML artifacts, and initial predictions exist."""
    init_db()
    with get_connection() as conn:
        student_count = conn.execute("SELECT COUNT(*) FROM students").fetchone()[0]
    if student_count == 0:
        seed_demo_students(reset=False, n_students=400)

    if not get_artifact_path().exists():
        train_and_save_model(refresh_all_predictions=True)
    else:
        load_model_bundle()
        with get_connection() as conn:
            pred_count = conn.execute("SELECT COUNT(*) FROM predictions").fetchone()[0]
        if pred_count == 0:
            refresh_student_predictions()


@asynccontextmanager
async def lifespan(_: FastAPI):
    bootstrap_application()
    yield


app = FastAPI(
    title="AI Student Performance Prediction API",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(dashboard.router)
app.include_router(students.router)
app.include_router(predict.router)


@app.get("/api/health")
def health_check() -> dict[str, object]:
    """Return API, SQLite database, and ML model readiness status."""
    with get_connection() as conn:
        students_total = int(conn.execute("SELECT COUNT(*) FROM students").fetchone()[0])
        predictions_total = int(conn.execute("SELECT COUNT(*) FROM predictions").fetchone()[0])

    bundle = load_model_bundle()
    return {
        "status": "ok",
        "database": "sqlite",
        "students_count": students_total,
        "predictions_count": predictions_total,
        "model_name": bundle["model_name"],
        "model_version": bundle["model_version"],
    }


FRONTEND_DIST = Path(__file__).resolve().parent.parent.parent / "frontend" / "dist"
if FRONTEND_DIST.exists():
    assets_dir = FRONTEND_DIST / "assets"
    if assets_dir.exists():
        app.mount("/assets", StaticFiles(directory=str(assets_dir)), name="assets")

    @app.get("/{full_path:path}", include_in_schema=False)
    def serve_react_spa(full_path: str):
        if full_path == "api" or full_path.startswith("api/"):
            raise HTTPException(status_code=404, detail="API endpoint not found")
        candidate = FRONTEND_DIST / full_path
        if full_path and candidate.is_file():
            return FileResponse(str(candidate))
        return FileResponse(str(FRONTEND_DIST / "index.html"))

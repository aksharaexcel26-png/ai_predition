from __future__ import annotations

import os
import shutil
import sqlite3
import tempfile
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

BACKEND_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BACKEND_DIR / "data"
ARTIFACTS_DIR = BACKEND_DIR / "ml" / "artifacts"
DEFAULT_DB_PATH = DATA_DIR / "student_performance.db"


def is_vercel_env() -> bool:
    """Return True when running inside Vercel's read-only serverless runtime."""
    return bool(os.environ.get("VERCEL") or os.environ.get("VERCEL_ENV"))


def get_writable_data_dir() -> Path:
    """Return a writable data directory (uses /tmp on Vercel)."""
    if is_vercel_env():
        return Path(tempfile.gettempdir()) / "edupredict_data"
    return DATA_DIR


def get_db_path() -> Path:
    """Resolve the active SQLite database path, copying bundled DB to /tmp on Vercel."""
    override = os.environ.get("STUDENT_PERF_DB_PATH")
    if override:
        return Path(override)

    if is_vercel_env():
        runtime_db = get_writable_data_dir() / "student_performance.db"
        if not runtime_db.exists() and DEFAULT_DB_PATH.is_file():
            runtime_db.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(DEFAULT_DB_PATH, runtime_db)
        return runtime_db

    return DEFAULT_DB_PATH


@contextmanager
def get_connection() -> Iterator[sqlite3.Connection]:
    """Yield a SQLite connection with Row access and foreign keys enabled."""
    db_path = get_db_path()
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db() -> None:
    """Create SQLite tables and indexes if they do not exist."""
    with get_connection() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS students (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                student_code TEXT UNIQUE NOT NULL,
                full_name TEXT NOT NULL,
                email TEXT NOT NULL,
                gender TEXT NOT NULL,
                grade_level TEXT NOT NULL,
                attendance_rate REAL NOT NULL,
                study_hours_per_week REAL NOT NULL,
                previous_score REAL NOT NULL,
                assignment_completion REAL NOT NULL,
                midterm_score REAL NOT NULL,
                sleep_hours REAL NOT NULL,
                extracurricular_hours REAL NOT NULL,
                tutoring_support INTEGER NOT NULL DEFAULT 0,
                internet_access INTEGER NOT NULL DEFAULT 1,
                parental_involvement TEXT NOT NULL,
                actual_final_score REAL,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS predictions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                student_id INTEGER,
                predicted_score REAL NOT NULL,
                pass_probability REAL NOT NULL,
                risk_level TEXT NOT NULL,
                performance_tier TEXT NOT NULL,
                top_factors_json TEXT NOT NULL,
                recommendations_json TEXT NOT NULL,
                model_version TEXT NOT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY (student_id) REFERENCES students(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS model_metrics (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                model_name TEXT NOT NULL,
                model_version TEXT NOT NULL,
                r2_score REAL NOT NULL,
                rmse REAL NOT NULL,
                mae REAL NOT NULL,
                classification_accuracy REAL NOT NULL,
                training_samples INTEGER NOT NULL,
                feature_importances_json TEXT NOT NULL,
                trained_at TEXT NOT NULL
            );

            CREATE INDEX IF NOT EXISTS idx_students_code ON students(student_code);
            CREATE INDEX IF NOT EXISTS idx_students_grade ON students(grade_level);
            CREATE INDEX IF NOT EXISTS idx_predictions_student_id ON predictions(student_id);
            CREATE INDEX IF NOT EXISTS idx_predictions_created_at ON predictions(created_at);
            """
        )

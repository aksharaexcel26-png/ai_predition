from __future__ import annotations

import csv
from datetime import datetime, timezone

import numpy as np

from app.database import get_connection, get_writable_data_dir, init_db

FIRST_NAMES = [
    "Aarav", "Sophia", "Liam", "Maya", "Noah", "Zara", "Ethan", "Ananya",
    "Lucas", "Olivia", "Rohan", "Emma", "Mateo", "Chloe", "Vivaan", "Isabella",
    "Daniel", "Priya", "Elijah", "Hannah", "Kabir", "Nora", "Julian", "Diya",
    "Caleb", "Elena", "Arjun", "Ava", "Gabriel", "Sana", "Samuel", "Lily",
]

LAST_NAMES = [
    "Sharma", "Patel", "Johnson", "Williams", "Chen", "Garcia", "Martinez", "Kim",
    "Nguyen", "Reddy", "Brown", "Miller", "Singh", "Lopez", "Wilson", "Anderson",
    "Taylor", "Verma", "Thomas", "Moore", "Gupta", "Jackson", "Lee", "Clark",
]

GRADE_LEVELS = ["Grade 10", "Grade 11", "Grade 12"]
GENDERS = ["Female", "Male", "Non-Binary"]
PARENTAL_LEVELS = ["Low", "Medium", "High"]


def generate_demo_rows(n_students: int = 400, seed: int = 42) -> list[dict[str, object]]:
    """Create a realistic synthetic dataset of student academic profiles and final scores."""
    rng = np.random.default_rng(seed)

    # Cohort archetypes: 0 = at-risk, 1 = average, 2 = high achiever
    archetypes = rng.choice([0, 1, 2], size=n_students, p=[0.22, 0.50, 0.28])

    attendance_rate = np.empty(n_students)
    study_hours = np.empty(n_students)
    previous_score = np.empty(n_students)
    assignment_completion = np.empty(n_students)
    midterm_score = np.empty(n_students)
    sleep_hours = np.empty(n_students)
    extracurricular_hours = np.empty(n_students)
    tutoring_support = np.empty(n_students, dtype=int)
    internet_access = np.empty(n_students, dtype=int)
    parental_involvement = []

    for i, arch in enumerate(archetypes):
        if arch == 0:
            attendance_rate[i] = rng.normal(66, 9)
            study_hours[i] = rng.normal(6.0, 3.0)
            previous_score[i] = rng.normal(48, 10)
            assignment_completion[i] = rng.normal(54, 13)
            midterm_score[i] = previous_score[i] + rng.normal(-2, 7)
            sleep_hours[i] = rng.normal(6.0, 1.1)
            extracurricular_hours[i] = rng.normal(4.5, 3.0)
            tutoring_support[i] = int(rng.random() < 0.20)
            internet_access[i] = int(rng.random() < 0.72)
            parental_involvement.append(str(rng.choice(PARENTAL_LEVELS, p=[0.50, 0.35, 0.15])))
        elif arch == 1:
            attendance_rate[i] = rng.normal(84, 7)
            study_hours[i] = rng.normal(13.0, 4.0)
            previous_score[i] = rng.normal(69, 9)
            assignment_completion[i] = rng.normal(78, 10)
            midterm_score[i] = previous_score[i] + rng.normal(1, 6)
            sleep_hours[i] = rng.normal(7.2, 0.9)
            extracurricular_hours[i] = rng.normal(4.0, 2.5)
            tutoring_support[i] = int(rng.random() < 0.38)
            internet_access[i] = int(rng.random() < 0.90)
            parental_involvement.append(str(rng.choice(PARENTAL_LEVELS, p=[0.20, 0.55, 0.25])))
        else:
            attendance_rate[i] = rng.normal(94, 4)
            study_hours[i] = rng.normal(20.5, 4.5)
            previous_score[i] = rng.normal(86, 7)
            assignment_completion[i] = rng.normal(93, 5)
            midterm_score[i] = previous_score[i] + rng.normal(1.5, 5)
            sleep_hours[i] = rng.normal(7.7, 0.7)
            extracurricular_hours[i] = rng.normal(5.0, 2.5)
            tutoring_support[i] = int(rng.random() < 0.48)
            internet_access[i] = int(rng.random() < 0.97)
            parental_involvement.append(str(rng.choice(PARENTAL_LEVELS, p=[0.08, 0.37, 0.55])))

    attendance_rate = np.clip(np.round(attendance_rate, 1), 40.0, 100.0)
    study_hours = np.clip(np.round(study_hours, 1), 1.0, 35.0)
    previous_score = np.clip(np.round(previous_score, 1), 25.0, 99.0)
    assignment_completion = np.clip(np.round(assignment_completion, 1), 25.0, 100.0)
    midterm_score = np.clip(np.round(midterm_score, 1), 22.0, 99.0)
    sleep_hours = np.clip(np.round(sleep_hours, 1), 4.0, 10.0)
    extracurricular_hours = np.clip(np.round(extracurricular_hours, 1), 0.0, 15.0)

    parental_bonus = np.array(
        [0.0 if p == "Low" else (1.8 if p == "Medium" else 3.6) for p in parental_involvement]
    )
    sleep_penalty = -1.6 * np.maximum(0.0, np.abs(sleep_hours - 7.6) - 0.9)
    study_effect = 4.2 * np.sqrt(study_hours)
    attendance_effect = 0.24 * attendance_rate - np.where(attendance_rate < 72, (72 - attendance_rate) * 0.25, 0.0)
    extracurricular_effect = np.where(
        extracurricular_hours <= 6,
        0.3 * extracurricular_hours,
        1.8 - 0.4 * (extracurricular_hours - 6),
    )

    raw_final = (
        0.38 * midterm_score
        + 0.22 * previous_score
        + 0.14 * assignment_completion
        + attendance_effect
        + study_effect
        + sleep_penalty
        + extracurricular_effect
        + 2.4 * tutoring_support
        + 2.0 * internet_access
        + parental_bonus
        - 16.5
        + rng.normal(0.0, 3.4, size=n_students)
    )
    actual_final_score = np.clip(np.round(raw_final, 1), 18.0, 99.5)

    grade_levels = rng.choice(GRADE_LEVELS, size=n_students, p=[0.34, 0.33, 0.33])
    genders = rng.choice(GENDERS, size=n_students, p=[0.48, 0.48, 0.04])

    rows: list[dict[str, object]] = []
    for i in range(n_students):
        first = FIRST_NAMES[(i * 7 + int(rng.integers(0, len(FIRST_NAMES)))) % len(FIRST_NAMES)]
        last = LAST_NAMES[(i * 11 + int(rng.integers(0, len(LAST_NAMES)))) % len(LAST_NAMES)]
        code = f"STU-{1001 + i}"
        email = f"{first.lower()}.{last.lower()}{1001 + i}@edupredict.demo"
        rows.append(
            {
                "student_code": code,
                "full_name": f"{first} {last}",
                "email": email,
                "gender": str(genders[i]),
                "grade_level": str(grade_levels[i]),
                "attendance_rate": float(attendance_rate[i]),
                "study_hours_per_week": float(study_hours[i]),
                "previous_score": float(previous_score[i]),
                "assignment_completion": float(assignment_completion[i]),
                "midterm_score": float(midterm_score[i]),
                "sleep_hours": float(sleep_hours[i]),
                "extracurricular_hours": float(extracurricular_hours[i]),
                "tutoring_support": int(tutoring_support[i]),
                "internet_access": int(internet_access[i]),
                "parental_involvement": str(parental_involvement[i]),
                "actual_final_score": float(actual_final_score[i]),
            }
        )

    out_dir = get_writable_data_dir()
    out_dir.mkdir(parents=True, exist_ok=True)
    csv_path = out_dir / "demo_students.csv"
    with csv_path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)

    return rows


def seed_demo_students(reset: bool = False, n_students: int = 400) -> int:
    """Seed the SQLite students table with synthetic demo records."""
    init_db()
    with get_connection() as conn:
        existing_count = conn.execute("SELECT COUNT(*) FROM students").fetchone()[0]
        if existing_count > 0 and not reset:
            return existing_count

        if reset:
            conn.execute("DELETE FROM predictions")
            conn.execute("DELETE FROM students")

        rows = generate_demo_rows(n_students=n_students)
        now = datetime.now(timezone.utc).isoformat()
        records = [
            (
                row["student_code"],
                row["full_name"],
                row["email"],
                row["gender"],
                row["grade_level"],
                row["attendance_rate"],
                row["study_hours_per_week"],
                row["previous_score"],
                row["assignment_completion"],
                row["midterm_score"],
                row["sleep_hours"],
                row["extracurricular_hours"],
                row["tutoring_support"],
                row["internet_access"],
                row["parental_involvement"],
                row["actual_final_score"],
                now,
                now,
            )
            for row in rows
        ]
        conn.executemany(
            """
            INSERT INTO students (
                student_code, full_name, email, gender, grade_level,
                attendance_rate, study_hours_per_week, previous_score,
                assignment_completion, midterm_score, sleep_hours,
                extracurricular_hours, tutoring_support, internet_access,
                parental_involvement, actual_final_score, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            records,
        )
        return len(records)


if __name__ == "__main__":
    count = seed_demo_students(reset=True)
    print(f"Seeded {count} demo student records.")

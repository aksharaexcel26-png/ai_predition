from __future__ import annotations

from typing import Literal, Optional

from pydantic import BaseModel, Field


class StudentFeatures(BaseModel):
    grade_level: Literal["Grade 10", "Grade 11", "Grade 12"] = "Grade 11"
    gender: Literal["Female", "Male", "Non-Binary"] = "Female"
    attendance_rate: float = Field(85.0, ge=0.0, le=100.0)
    study_hours_per_week: float = Field(14.0, ge=0.0, le=60.0)
    previous_score: float = Field(72.0, ge=0.0, le=100.0)
    assignment_completion: float = Field(80.0, ge=0.0, le=100.0)
    midterm_score: float = Field(74.0, ge=0.0, le=100.0)
    sleep_hours: float = Field(7.5, ge=2.0, le=14.0)
    extracurricular_hours: float = Field(4.0, ge=0.0, le=30.0)
    tutoring_support: int = Field(0, ge=0, le=1)
    internet_access: int = Field(1, ge=0, le=1)
    parental_involvement: Literal["Low", "Medium", "High"] = "Medium"


class StudentCreate(StudentFeatures):
    student_code: Optional[str] = Field(None, min_length=3, max_length=32)
    full_name: str = Field(..., min_length=2, max_length=120)
    email: str = Field(..., min_length=5, max_length=150)
    actual_final_score: Optional[float] = Field(None, ge=0.0, le=100.0)


class StudentUpdate(BaseModel):
    full_name: Optional[str] = Field(None, min_length=2, max_length=120)
    email: Optional[str] = Field(None, min_length=5, max_length=150)
    grade_level: Optional[Literal["Grade 10", "Grade 11", "Grade 12"]] = None
    gender: Optional[Literal["Female", "Male", "Non-Binary"]] = None
    attendance_rate: Optional[float] = Field(None, ge=0.0, le=100.0)
    study_hours_per_week: Optional[float] = Field(None, ge=0.0, le=60.0)
    previous_score: Optional[float] = Field(None, ge=0.0, le=100.0)
    assignment_completion: Optional[float] = Field(None, ge=0.0, le=100.0)
    midterm_score: Optional[float] = Field(None, ge=0.0, le=100.0)
    sleep_hours: Optional[float] = Field(None, ge=2.0, le=14.0)
    extracurricular_hours: Optional[float] = Field(None, ge=0.0, le=30.0)
    tutoring_support: Optional[int] = Field(None, ge=0, le=1)
    internet_access: Optional[int] = Field(None, ge=0, le=1)
    parental_involvement: Optional[Literal["Low", "Medium", "High"]] = None
    actual_final_score: Optional[float] = Field(None, ge=0.0, le=100.0)


class PredictRequest(StudentFeatures):
    full_name: Optional[str] = Field(None, min_length=2, max_length=120)
    email: Optional[str] = Field(None, min_length=5, max_length=150)
    save_as_student: bool = False

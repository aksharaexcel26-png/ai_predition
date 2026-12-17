import React, { useEffect, useState } from "react";
import { X } from "lucide-react";

const DEFAULT_FORM = {
  full_name: "",
  email: "",
  grade_level: "Grade 11",
  gender: "Female",
  attendance_rate: 85,
  study_hours_per_week: 14,
  previous_score: 72,
  assignment_completion: 82,
  midterm_score: 74,
  sleep_hours: 7.5,
  extracurricular_hours: 4,
  tutoring_support: 0,
  internet_access: 1,
  parental_involvement: "Medium",
  actual_final_score: "",
};

export function StudentFormModal({ open, initialStudent, onClose, onSave, saving }) {
  const [form, setForm] = useState(DEFAULT_FORM);
  const [error, setError] = useState("");

  useEffect(() => {
    if (!open) return;
    setError("");
    if (initialStudent) {
      setForm({
        full_name: initialStudent.full_name || "",
        email: initialStudent.email || "",
        grade_level: initialStudent.grade_level || "Grade 11",
        gender: initialStudent.gender || "Female",
        attendance_rate: initialStudent.attendance_rate ?? 85,
        study_hours_per_week: initialStudent.study_hours_per_week ?? 14,
        previous_score: initialStudent.previous_score ?? 72,
        assignment_completion: initialStudent.assignment_completion ?? 82,
        midterm_score: initialStudent.midterm_score ?? 74,
        sleep_hours: initialStudent.sleep_hours ?? 7.5,
        extracurricular_hours: initialStudent.extracurricular_hours ?? 4,
        tutoring_support: initialStudent.tutoring_support ?? 0,
        internet_access: initialStudent.internet_access ?? 1,
        parental_involvement: initialStudent.parental_involvement || "Medium",
        actual_final_score:
          initialStudent.actual_final_score !== null &&
          initialStudent.actual_final_score !== undefined
            ? String(initialStudent.actual_final_score)
            : "",
      });
    } else {
      setForm(DEFAULT_FORM);
    }
  }, [open, initialStudent]);

  if (!open) return null;

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError("");
    if (!form.full_name.trim() || !form.email.trim()) {
      setError("Full name and email are required.");
      return;
    }

    const payload = {
      ...form,
      full_name: form.full_name.trim(),
      email: form.email.trim(),
      attendance_rate: Number(form.attendance_rate),
      study_hours_per_week: Number(form.study_hours_per_week),
      previous_score: Number(form.previous_score),
      assignment_completion: Number(form.assignment_completion),
      midterm_score: Number(form.midterm_score),
      sleep_hours: Number(form.sleep_hours),
      extracurricular_hours: Number(form.extracurricular_hours),
      tutoring_support: Number(form.tutoring_support),
      internet_access: Number(form.internet_access),
      actual_final_score:
        form.actual_final_score === "" ? null : Number(form.actual_final_score),
    };

    try {
      await onSave(payload);
    } catch (err) {
      setError(err.message || "Failed to save student.");
    }
  };

  return (
    <div className="overlay" onClick={onClose}>
      <div className="modal" onClick={(e) => e.stopPropagation()}>
        <div className="card-header">
          <div>
            <h2 className="card-title" style={{ fontSize: 18 }}>
              {initialStudent ? `Edit Student (${initialStudent.student_code})` : "Add New Student"}
            </h2>
            <p className="card-desc">
              Saving will store the profile in SQLite and generate an updated AI prediction.
            </p>
          </div>
          <button className="btn btn-secondary btn-sm" onClick={onClose} type="button">
            <X size={16} />
          </button>
        </div>

        {error && <div className="alert-banner alert-error">{error}</div>}

        <form onSubmit={handleSubmit}>
          <div className="form-grid">
            <div className="field">
              <label className="field-label">Full Name</label>
              <input
                className="input"
                value={form.full_name}
                onChange={(e) => setForm({ ...form, full_name: e.target.value })}
                placeholder="e.g. Ananya Verma"
                required
              />
            </div>

            <div className="field">
              <label className="field-label">Email</label>
              <input
                className="input"
                type="email"
                value={form.email}
                onChange={(e) => setForm({ ...form, email: e.target.value })}
                placeholder="student@edupredict.demo"
                required
              />
            </div>

            <div className="field">
              <label className="field-label">Grade Level</label>
              <select
                className="select"
                value={form.grade_level}
                onChange={(e) => setForm({ ...form, grade_level: e.target.value })}
              >
                <option value="Grade 10">Grade 10</option>
                <option value="Grade 11">Grade 11</option>
                <option value="Grade 12">Grade 12</option>
              </select>
            </div>

            <div className="field">
              <label className="field-label">Gender</label>
              <select
                className="select"
                value={form.gender}
                onChange={(e) => setForm({ ...form, gender: e.target.value })}
              >
                <option value="Female">Female</option>
                <option value="Male">Male</option>
                <option value="Non-Binary">Non-Binary</option>
              </select>
            </div>

            <div className="field">
              <label className="field-label">
                <span>Attendance Rate (%)</span>
                <span className="field-val">{form.attendance_rate}%</span>
              </label>
              <input
                type="range"
                min="35"
                max="100"
                step="0.5"
                value={form.attendance_rate}
                onChange={(e) => setForm({ ...form, attendance_rate: Number(e.target.value) })}
              />
            </div>

            <div className="field">
              <label className="field-label">
                <span>Weekly Study Hours</span>
                <span className="field-val">{form.study_hours_per_week}h</span>
              </label>
              <input
                type="range"
                min="1"
                max="35"
                step="0.5"
                value={form.study_hours_per_week}
                onChange={(e) =>
                  setForm({ ...form, study_hours_per_week: Number(e.target.value) })
                }
              />
            </div>

            <div className="field">
              <label className="field-label">
                <span>Previous Score</span>
                <span className="field-val">{form.previous_score}</span>
              </label>
              <input
                type="range"
                min="20"
                max="100"
                step="0.5"
                value={form.previous_score}
                onChange={(e) => setForm({ ...form, previous_score: Number(e.target.value) })}
              />
            </div>

            <div className="field">
              <label className="field-label">
                <span>Midterm Score</span>
                <span className="field-val">{form.midterm_score}</span>
              </label>
              <input
                type="range"
                min="20"
                max="100"
                step="0.5"
                value={form.midterm_score}
                onChange={(e) => setForm({ ...form, midterm_score: Number(e.target.value) })}
              />
            </div>

            <div className="field">
              <label className="field-label">
                <span>Assignment Completion (%)</span>
                <span className="field-val">{form.assignment_completion}%</span>
              </label>
              <input
                type="range"
                min="20"
                max="100"
                step="0.5"
                value={form.assignment_completion}
                onChange={(e) =>
                  setForm({ ...form, assignment_completion: Number(e.target.value) })
                }
              />
            </div>

            <div className="field">
              <label className="field-label">
                <span>Sleep Hours / Night</span>
                <span className="field-val">{form.sleep_hours}h</span>
              </label>
              <input
                type="range"
                min="4"
                max="10"
                step="0.5"
                value={form.sleep_hours}
                onChange={(e) => setForm({ ...form, sleep_hours: Number(e.target.value) })}
              />
            </div>

            <div className="field">
              <label className="field-label">
                <span>Extracurricular Hours</span>
                <span className="field-val">{form.extracurricular_hours}h</span>
              </label>
              <input
                type="range"
                min="0"
                max="15"
                step="0.5"
                value={form.extracurricular_hours}
                onChange={(e) =>
                  setForm({ ...form, extracurricular_hours: Number(e.target.value) })
                }
              />
            </div>

            <div className="field">
              <label className="field-label">Parental Involvement</label>
              <select
                className="select"
                value={form.parental_involvement}
                onChange={(e) => setForm({ ...form, parental_involvement: e.target.value })}
              >
                <option value="Low">Low</option>
                <option value="Medium">Medium</option>
                <option value="High">High</option>
              </select>
            </div>

            <div className="field">
              <label className="field-label">Tutoring Support</label>
              <select
                className="select"
                value={form.tutoring_support}
                onChange={(e) => setForm({ ...form, tutoring_support: Number(e.target.value) })}
              >
                <option value={0}>No</option>
                <option value={1}>Yes</option>
              </select>
            </div>

            <div className="field">
              <label className="field-label">Home Internet Access</label>
              <select
                className="select"
                value={form.internet_access}
                onChange={(e) => setForm({ ...form, internet_access: Number(e.target.value) })}
              >
                <option value={1}>Yes</option>
                <option value={0}>No</option>
              </select>
            </div>

            <div className="field">
              <label className="field-label">Actual Final Score (Optional, for retraining)</label>
              <input
                className="input"
                type="number"
                min="0"
                max="100"
                step="0.1"
                value={form.actual_final_score}
                onChange={(e) => setForm({ ...form, actual_final_score: e.target.value })}
                placeholder="Leave blank if upcoming"
              />
            </div>
          </div>

          <div
            style={{
              display: "flex",
              justifyContent: "flex-end",
              gap: 10,
              marginTop: 22,
              paddingTop: 14,
              borderTop: "1px solid var(--border)",
            }}
          >
            <button type="button" className="btn btn-secondary" onClick={onClose}>
              Cancel
            </button>
            <button type="submit" className="btn btn-primary" disabled={saving}>
              {saving ? "Saving & Predicting..." : initialStudent ? "Update Student" : "Create Student"}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}

import React, { useEffect, useState } from "react";
import { ArrowDownRight, ArrowUpRight, Lightbulb, Save, Sparkles } from "lucide-react";
import { api } from "../api/client";
import { ScoreGauge, TierBadge } from "../components/Badges";

const PRESETS = {
  struggling: {
    grade_level: "Grade 10",
    gender: "Male",
    attendance_rate: 64,
    study_hours_per_week: 5.5,
    previous_score: 48,
    assignment_completion: 52,
    midterm_score: 46,
    sleep_hours: 5.5,
    extracurricular_hours: 6,
    tutoring_support: 0,
    internet_access: 1,
    parental_involvement: "Low",
  },
  average: {
    grade_level: "Grade 11",
    gender: "Female",
    attendance_rate: 84,
    study_hours_per_week: 13,
    previous_score: 70,
    assignment_completion: 80,
    midterm_score: 71,
    sleep_hours: 7.2,
    extracurricular_hours: 4,
    tutoring_support: 0,
    internet_access: 1,
    parental_involvement: "Medium",
  },
  high: {
    grade_level: "Grade 12",
    gender: "Female",
    attendance_rate: 96,
    study_hours_per_week: 22,
    previous_score: 89,
    assignment_completion: 95,
    midterm_score: 91,
    sleep_hours: 8.0,
    extracurricular_hours: 4.5,
    tutoring_support: 1,
    internet_access: 1,
    parental_involvement: "High",
  },
};

export function PredictorPage({ onStudentSaved }) {
  const [form, setForm] = useState(PRESETS.average);
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const [studentName, setStudentName] = useState("");
  const [studentEmail, setStudentEmail] = useState("");
  const [saving, setSaving] = useState(false);
  const [notice, setNotice] = useState(null);

  useEffect(() => {
    const timer = setTimeout(async () => {
      setLoading(true);
      try {
        const res = await api.predictPerformance(form);
        setResult(res);
      } catch (err) {
        setNotice({ type: "error", text: err.message });
      } finally {
        setLoading(false);
      }
    }, 180);
    return () => clearTimeout(timer);
  }, [form]);

  const handleSaveAsStudent = async (e) => {
    e.preventDefault();
    if (!studentName.trim()) {
      setNotice({ type: "error", text: "Enter a student name before saving to SQLite." });
      return;
    }
    setSaving(true);
    setNotice(null);
    try {
      const res = await api.predictPerformance({
        ...form,
        full_name: studentName.trim(),
        email: studentEmail.trim() || undefined,
        save_as_student: true,
      });
      setResult(res);
      setStudentName("");
      setStudentEmail("");
      setNotice({
        type: "success",
        text: `Saved ${res.saved_student.full_name} (${res.saved_student.student_code}) to SQLite!`,
      });
      if (onStudentSaved) onStudentSaved();
    } catch (err) {
      setNotice({ type: "error", text: err.message });
    } finally {
      setSaving(false);
    }
  };

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">AI Performance Predictor</h1>
          <p className="page-subtitle">
            Adjust study habits and academic metrics for live ML score &amp; risk simulation
          </p>
        </div>
        <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
          <button
            className="btn btn-secondary btn-sm"
            onClick={() => setForm(PRESETS.struggling)}
            type="button"
          >
            Preset: At-Risk
          </button>
          <button
            className="btn btn-secondary btn-sm"
            onClick={() => setForm(PRESETS.average)}
            type="button"
          >
            Preset: Average
          </button>
          <button
            className="btn btn-secondary btn-sm"
            onClick={() => setForm(PRESETS.high)}
            type="button"
          >
            Preset: High Achiever
          </button>
        </div>
      </div>

      {notice && (
        <div className={`alert-banner ${notice.type === "error" ? "alert-error" : "alert-success"}`}>
          <span>{notice.text}</span>
          <button
            className="btn btn-secondary btn-sm"
            onClick={() => setNotice(null)}
            type="button"
          >
            Dismiss
          </button>
        </div>
      )}

      <div className="predictor-grid">
        <div className="card">
          <div className="card-header">
            <div>
              <h3 className="card-title">Student Feature Controls</h3>
              <p className="card-desc">Every adjustment runs live inference against the trained model</p>
            </div>
            <Sparkles size={18} color="#4f46e5" />
          </div>

          <div className="form-grid">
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
                <span>Attendance Rate</span>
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
                <span>Previous Term Score</span>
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
                <span>Assignment Completion</span>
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
          </div>

          <form
            onSubmit={handleSaveAsStudent}
            style={{
              marginTop: 22,
              paddingTop: 16,
              borderTop: "1px solid var(--border)",
            }}
          >
            <div style={{ fontSize: 13, fontWeight: 600, marginBottom: 10 }}>
              Save Simulation to Student Directory (SQLite)
            </div>
            <div className="form-grid" style={{ alignItems: "end" }}>
              <div className="field">
                <label className="field-label">Student Full Name</label>
                <input
                  className="input"
                  value={studentName}
                  onChange={(e) => setStudentName(e.target.value)}
                  placeholder="e.g. Kabir Nair"
                />
              </div>
              <div className="field">
                <label className="field-label">Email (Optional)</label>
                <input
                  className="input"
                  type="email"
                  value={studentEmail}
                  onChange={(e) => setStudentEmail(e.target.value)}
                  placeholder="auto-generated if blank"
                />
              </div>
            </div>
            <button
              type="submit"
              className="btn btn-primary"
              style={{ marginTop: 12 }}
              disabled={saving}
            >
              <Save size={15} />
              {saving ? "Saving to SQLite..." : "Save as New Student"}
            </button>
          </form>
        </div>

        <div style={{ display: "flex", flexDirection: "column", gap: 16 }}>
          <div className="card">
            <div className="card-header">
              <div>
                <h3 className="card-title">Live AI Forecast</h3>
                <p className="card-desc">
                  {loading
                    ? "Computing prediction..."
                    : `Model ${result?.model_version || ""}`}
                </p>
              </div>
              {result && <TierBadge tier={result.performance_tier} />}
            </div>

            {result ? (
              <ScoreGauge
                score={result.predicted_score}
                passProbability={result.pass_probability}
                riskLevel={result.risk_level}
              />
            ) : (
              <div style={{ padding: 20, color: "var(--text-muted)" }}>Running inference...</div>
            )}
          </div>

          {result?.top_factors?.length > 0 && (
            <div className="card">
              <h3 className="card-title" style={{ marginBottom: 12 }}>
                What Is Driving This Score?
              </h3>
              <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
                {result.top_factors.map((f) => {
                  const pos = f.impact >= 0;
                  return (
                    <div
                      key={f.feature}
                      style={{
                        display: "flex",
                        alignItems: "center",
                        justifyContent: "space-between",
                        padding: "9px 12px",
                        borderRadius: 9,
                        background: "var(--surface-muted)",
                        fontSize: 13,
                      }}
                    >
                      <div>
                        <span style={{ fontWeight: 600 }}>{f.label}</span>
                        <span style={{ color: "var(--text-muted)", marginLeft: 8 }}>
                          ({f.value})
                        </span>
                      </div>
                      <span
                        className="tabular-nums"
                        style={{
                          display: "inline-flex",
                          alignItems: "center",
                          gap: 3,
                          fontWeight: 700,
                          color: pos ? "var(--emerald)" : "var(--rose)",
                        }}
                      >
                        {pos ? <ArrowUpRight size={15} /> : <ArrowDownRight size={15} />}
                        {pos ? "+" : ""}
                        {f.impact.toFixed(1)} pts
                      </span>
                    </div>
                  );
                })}
              </div>
            </div>
          )}

          {result?.recommendations?.length > 0 && (
            <div className="card">
              <h3 className="card-title" style={{ marginBottom: 12 }}>
                Recommended Score Boosters
              </h3>
              <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
                {result.recommendations.map((rec, idx) => (
                  <div
                    key={idx}
                    style={{
                      display: "flex",
                      alignItems: "flex-start",
                      gap: 10,
                      padding: "10px 12px",
                      borderRadius: 9,
                      background: "var(--primary-soft)",
                      fontSize: 13,
                    }}
                  >
                    <Lightbulb size={16} color="#4f46e5" style={{ marginTop: 2, flexShrink: 0 }} />
                    <div>
                      <div style={{ fontWeight: 500 }}>{rec.title}</div>
                      {rec.estimated_gain > 0 && (
                        <div style={{ fontSize: 12, color: "#4338ca", fontWeight: 700, marginTop: 2 }}>
                          +{rec.estimated_gain} predicted pts
                        </div>
                      )}
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

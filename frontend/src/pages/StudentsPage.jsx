import React, { useCallback, useEffect, useState } from "react";
import { Eye, Pencil, Plus, Search, Trash2 } from "lucide-react";
import { api } from "../api/client";
import { RiskBadge, TierBadge } from "../components/Badges";
import { StudentFormModal } from "../components/StudentFormModal";

export function StudentsPage({ onInspectStudent, onDataChanged }) {
  const [data, setData] = useState({ items: [], total: 0, page: 1, total_pages: 1 });
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState("");
  const [riskFilter, setRiskFilter] = useState("All");
  const [gradeFilter, setGradeFilter] = useState("All");
  const [sortBy, setSortBy] = useState("created_at");
  const [sortDir, setSortDir] = useState("desc");
  const [page, setPage] = useState(1);

  const [modalOpen, setModalOpen] = useState(false);
  const [editingStudent, setEditingStudent] = useState(null);
  const [saving, setSaving] = useState(false);
  const [notice, setNotice] = useState(null);

  const loadStudents = useCallback(async () => {
    setLoading(true);
    try {
      const res = await api.listStudents({
        q: search,
        risk_level: riskFilter,
        grade_level: gradeFilter,
        sort_by: sortBy,
        sort_dir: sortDir,
        page,
        page_size: 12,
      });
      setData(res);
    } catch (err) {
      setNotice({ type: "error", text: err.message });
    } finally {
      setLoading(false);
    }
  }, [search, riskFilter, gradeFilter, sortBy, sortDir, page]);

  useEffect(() => {
    const t = setTimeout(loadStudents, 160);
    return () => clearTimeout(t);
  }, [loadStudents]);

  const handleSave = async (payload) => {
    setSaving(true);
    try {
      if (editingStudent) {
        await api.updateStudent(editingStudent.id, payload);
        setNotice({ type: "success", text: `Updated ${payload.full_name} and refreshed AI prediction.` });
      } else {
        await api.createStudent(payload);
        setNotice({ type: "success", text: `Added ${payload.full_name} to SQLite with AI forecast.` });
      }
      setModalOpen(false);
      setEditingStudent(null);
      await loadStudents();
      if (onDataChanged) onDataChanged();
    } finally {
      setSaving(false);
    }
  };

  const handleDelete = async (student) => {
    if (!window.confirm(`Delete ${student.full_name} (${student.student_code})?`)) return;
    try {
      await api.deleteStudent(student.id);
      setNotice({ type: "success", text: `Removed ${student.full_name}.` });
      await loadStudents();
      if (onDataChanged) onDataChanged();
    } catch (err) {
      setNotice({ type: "error", text: err.message });
    }
  };

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">Students Directory</h1>
          <p className="page-subtitle">
            Manage {data.total} SQLite student records, inspect AI drivers, and track interventions
          </p>
        </div>
        <button
          className="btn btn-primary"
          onClick={() => {
            setEditingStudent(null);
            setModalOpen(true);
          }}
        >
          <Plus size={16} />
          Add Student
        </button>
      </div>

      {notice && (
        <div className={`alert-banner ${notice.type === "error" ? "alert-error" : "alert-success"}`}>
          <span>{notice.text}</span>
          <button className="btn btn-secondary btn-sm" onClick={() => setNotice(null)}>
            Dismiss
          </button>
        </div>
      )}

      <div className="card">
        <div className="toolbar">
          <div style={{ position: "relative", flex: "1 1 240px" }}>
            <Search
              size={15}
              color="#64748b"
              style={{ position: "absolute", left: 11, top: "50%", transform: "translateY(-50%)" }}
            />
            <input
              className="input"
              style={{ paddingLeft: 34 }}
              placeholder="Search name, code (STU-1001), or email..."
              value={search}
              onChange={(e) => {
                setSearch(e.target.value);
                setPage(1);
              }}
            />
          </div>

          <select
            className="select"
            style={{ width: 165 }}
            value={riskFilter}
            onChange={(e) => {
              setRiskFilter(e.target.value);
              setPage(1);
            }}
          >
            <option value="All">All Risk Levels</option>
            <option value="High Risk">High Risk</option>
            <option value="Moderate Risk">Moderate Risk</option>
            <option value="Low Risk">Low Risk</option>
          </select>

          <select
            className="select"
            style={{ width: 145 }}
            value={gradeFilter}
            onChange={(e) => {
              setGradeFilter(e.target.value);
              setPage(1);
            }}
          >
            <option value="All">All Grades</option>
            <option value="Grade 10">Grade 10</option>
            <option value="Grade 11">Grade 11</option>
            <option value="Grade 12">Grade 12</option>
          </select>

          <select
            className="select"
            style={{ width: 185 }}
            value={`${sortBy}:${sortDir}`}
            onChange={(e) => {
              const [col, dir] = e.target.value.split(":");
              setSortBy(col);
              setSortDir(dir);
            }}
          >
            <option value="created_at:desc">Newest First</option>
            <option value="predicted_score:asc">Predicted Score (Low-High)</option>
            <option value="predicted_score:desc">Predicted Score (High-Low)</option>
            <option value="attendance_rate:asc">Attendance (Low-High)</option>
            <option value="full_name:asc">Name (A-Z)</option>
          </select>
        </div>

        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Student</th>
                <th>Grade</th>
                <th>Attendance</th>
                <th>Study Hrs</th>
                <th>Midterm</th>
                <th>Predicted</th>
                <th>Pass Prob</th>
                <th>Tier</th>
                <th>Risk</th>
                <th style={{ textAlign: "right" }}>Actions</th>
              </tr>
            </thead>
            <tbody>
              {loading ? (
                <tr>
                  <td colSpan={10} style={{ textAlign: "center", padding: 30, color: "var(--text-muted)" }}>
                    Loading students...
                  </td>
                </tr>
              ) : data.items.length === 0 ? (
                <tr>
                  <td colSpan={10} style={{ textAlign: "center", padding: 30, color: "var(--text-muted)" }}>
                    No matching students found.
                  </td>
                </tr>
              ) : (
                data.items.map((s) => (
                  <tr key={s.id}>
                    <td>
                      <div style={{ fontWeight: 600 }}>{s.full_name}</div>
                      <div style={{ fontSize: 12, color: "var(--text-muted)" }}>{s.student_code}</div>
                    </td>
                    <td>{s.grade_level}</td>
                    <td className="tabular-nums">{s.attendance_rate}%</td>
                    <td className="tabular-nums">{s.study_hours_per_week}h</td>
                    <td className="tabular-nums">{s.midterm_score}</td>
                    <td className="tabular-nums" style={{ fontWeight: 700 }}>
                      {s.prediction ? s.prediction.predicted_score.toFixed(1) : "—"}
                    </td>
                    <td className="tabular-nums">
                      {s.prediction ? `${s.prediction.pass_probability.toFixed(1)}%` : "—"}
                    </td>
                    <td>{s.prediction && <TierBadge tier={s.prediction.performance_tier} />}</td>
                    <td>{s.prediction && <RiskBadge riskLevel={s.prediction.risk_level} />}</td>
                    <td>
                      <div style={{ display: "flex", justifyContent: "flex-end", gap: 6 }}>
                        <button
                          className="btn btn-secondary btn-sm"
                          onClick={() => onInspectStudent(s.id)}
                          title="Inspect AI Details"
                        >
                          <Eye size={14} />
                        </button>
                        <button
                          className="btn btn-secondary btn-sm"
                          onClick={() => {
                            setEditingStudent(s);
                            setModalOpen(true);
                          }}
                          title="Edit Student"
                        >
                          <Pencil size={14} />
                        </button>
                        <button
                          className="btn btn-secondary btn-sm"
                          onClick={() => handleDelete(s)}
                          title="Delete Student"
                          style={{ color: "var(--rose)" }}
                        >
                          <Trash2 size={14} />
                        </button>
                      </div>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>

        <div
          style={{
            display: "flex",
            justifyContent: "space-between",
            alignItems: "center",
            marginTop: 16,
            fontSize: 13,
            color: "var(--text-muted)",
          }}
        >
          <span>
            Showing page <strong>{data.page}</strong> of <strong>{data.total_pages}</strong> (
            {data.total} total)
          </span>
          <div style={{ display: "flex", gap: 8 }}>
            <button
              className="btn btn-secondary btn-sm"
              disabled={page <= 1}
              onClick={() => setPage((p) => Math.max(1, p - 1))}
            >
              Previous
            </button>
            <button
              className="btn btn-secondary btn-sm"
              disabled={page >= data.total_pages}
              onClick={() => setPage((p) => p + 1)}
            >
              Next
            </button>
          </div>
        </div>
      </div>

      <StudentFormModal
        open={modalOpen}
        initialStudent={editingStudent}
        onClose={() => {
          setModalOpen(false);
          setEditingStudent(null);
        }}
        onSave={handleSave}
        saving={saving}
      />
    </div>
  );
}

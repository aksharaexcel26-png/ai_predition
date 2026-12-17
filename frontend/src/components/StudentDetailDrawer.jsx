import React from "react";
import { ArrowDownRight, ArrowUpRight, Lightbulb, Pencil, X } from "lucide-react";
import { ScoreGauge, TierBadge } from "./Badges";

export function StudentDetailDrawer({ student, loading, onClose, onEdit }) {
  if (!student && !loading) return null;

  const pred = student?.prediction;

  return (
    <div className="drawer-overlay" onClick={onClose}>
      <div className="drawer" onClick={(e) => e.stopPropagation()}>
        <div className="card-header">
          <div>
            <div style={{ fontSize: 12, color: "var(--primary)", fontWeight: 700 }}>
              {student?.student_code || "Loading..."}
            </div>
            <h2 className="card-title" style={{ fontSize: 20 }}>
              {student?.full_name || "Student Profile"}
            </h2>
            <p className="card-desc">
              {student?.grade_level} • {student?.gender} • {student?.email}
            </p>
          </div>
          <div style={{ display: "flex", gap: 8 }}>
            {student && onEdit && (
              <button
                className="btn btn-secondary btn-sm"
                onClick={() => onEdit(student)}
                title="Edit Student"
              >
                <Pencil size={14} /> Edit
              </button>
            )}
            <button className="btn btn-secondary btn-sm" onClick={onClose}>
              <X size={16} />
            </button>
          </div>
        </div>

        {loading ? (
          <div style={{ padding: 30, color: "var(--text-muted)" }}>Loading student analytics...</div>
        ) : (
          <div style={{ display: "flex", flexDirection: "column", gap: 18 }}>
            {pred && (
              <div className="card" style={{ background: "#f8fafc" }}>
                <div style={{ display: "flex", justifyContent: "space-between", marginBottom: 12 }}>
                  <span style={{ fontSize: 13, fontWeight: 600 }}>AI Performance Forecast</span>
                  <TierBadge tier={pred.performance_tier} />
                </div>
                <ScoreGauge
                  score={pred.predicted_score}
                  passProbability={pred.pass_probability}
                  riskLevel={pred.risk_level}
                />
                {student.actual_final_score !== null && student.actual_final_score !== undefined && (
                  <div
                    style={{
                      marginTop: 12,
                      paddingTop: 10,
                      borderTop: "1px solid var(--border)",
                      fontSize: 13,
                      display: "flex",
                      justifyContent: "space-between",
                    }}
                  >
                    <span style={{ color: "var(--text-muted)" }}>Recorded Actual Final Score</span>
                    <strong className="tabular-nums">{student.actual_final_score.toFixed(1)} / 100</strong>
                  </div>
                )}
              </div>
            )}

            <div className="card">
              <h3 className="card-title" style={{ marginBottom: 12 }}>
                Academic & Habit Snapshot
              </h3>
              <div className="form-grid" style={{ gap: 10, fontSize: 13 }}>
                <div>
                  <span style={{ color: "var(--text-muted)" }}>Attendance:</span>{" "}
                  <strong>{student.attendance_rate}%</strong>
                </div>
                <div>
                  <span style={{ color: "var(--text-muted)" }}>Weekly Study:</span>{" "}
                  <strong>{student.study_hours_per_week} hrs</strong>
                </div>
                <div>
                  <span style={{ color: "var(--text-muted)" }}>Midterm Score:</span>{" "}
                  <strong>{student.midterm_score}</strong>
                </div>
                <div>
                  <span style={{ color: "var(--text-muted)" }}>Previous Score:</span>{" "}
                  <strong>{student.previous_score}</strong>
                </div>
                <div>
                  <span style={{ color: "var(--text-muted)" }}>Assignments:</span>{" "}
                  <strong>{student.assignment_completion}%</strong>
                </div>
                <div>
                  <span style={{ color: "var(--text-muted)" }}>Sleep / Night:</span>{" "}
                  <strong>{student.sleep_hours} hrs</strong>
                </div>
                <div>
                  <span style={{ color: "var(--text-muted)" }}>Tutoring:</span>{" "}
                  <strong>{student.tutoring_support ? "Yes" : "No"}</strong>
                </div>
                <div>
                  <span style={{ color: "var(--text-muted)" }}>Parental Support:</span>{" "}
                  <strong>{student.parental_involvement}</strong>
                </div>
              </div>
            </div>

            {pred?.top_factors?.length > 0 && (
              <div className="card">
                <h3 className="card-title" style={{ marginBottom: 10 }}>
                  Key Prediction Drivers
                </h3>
                <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
                  {pred.top_factors.map((f) => {
                    const pos = f.impact >= 0;
                    return (
                      <div
                        key={f.feature}
                        style={{
                          display: "flex",
                          alignItems: "center",
                          justifyContent: "space-between",
                          padding: "8px 10px",
                          borderRadius: 8,
                          background: "#f8fafc",
                          fontSize: 13,
                        }}
                      >
                        <div>
                          <div style={{ fontWeight: 600 }}>{f.label}</div>
                          <div style={{ fontSize: 12, color: "var(--text-muted)" }}>
                            Current: {f.value}
                          </div>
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

            {pred?.recommendations?.length > 0 && (
              <div className="card">
                <h3 className="card-title" style={{ marginBottom: 10 }}>
                  AI Intervention Recommendations
                </h3>
                <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
                  {pred.recommendations.map((rec, idx) => (
                    <div
                      key={idx}
                      style={{
                        display: "flex",
                        alignItems: "flex-start",
                        gap: 10,
                        padding: "9px 11px",
                        borderRadius: 8,
                        background: "#eef2ff",
                        fontSize: 13,
                      }}
                    >
                      <Lightbulb size={16} color="#4f46e5" style={{ marginTop: 2, flexShrink: 0 }} />
                      <div style={{ flex: 1 }}>
                        <div style={{ fontWeight: 500 }}>{rec.title}</div>
                        {rec.estimated_gain > 0 && (
                          <div style={{ fontSize: 12, color: "#4338ca", fontWeight: 600, marginTop: 2 }}>
                            Estimated score gain: +{rec.estimated_gain} pts
                          </div>
                        )}
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            )}

            {student.prediction_history?.length > 0 && (
              <div className="card">
                <h3 className="card-title" style={{ marginBottom: 10 }}>
                  Prediction History ({student.prediction_history.length})
                </h3>
                <div style={{ display: "flex", flexDirection: "column", gap: 6 }}>
                  {student.prediction_history.map((h) => (
                    <div
                      key={h.id}
                      style={{
                        display: "flex",
                        justifyContent: "space-between",
                        fontSize: 12,
                        padding: "6px 0",
                        borderBottom: "1px solid var(--border)",
                      }}
                    >
                      <span style={{ color: "var(--text-muted)" }}>
                        {new Date(h.created_at).toLocaleString()}
                      </span>
                      <span className="tabular-nums" style={{ fontWeight: 700 }}>
                        {h.predicted_score.toFixed(1)} pts ({h.risk_level})
                      </span>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  );
}

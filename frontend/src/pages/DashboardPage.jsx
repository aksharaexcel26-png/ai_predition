import React from "react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Pie,
  PieChart,
  ResponsiveContainer,
  Scatter,
  ScatterChart,
  Tooltip,
  XAxis,
  YAxis,
  ZAxis,
} from "recharts";
import { AlertTriangle, Award, BrainCircuit, Eye, RefreshCw, Users } from "lucide-react";
import { RiskBadge } from "../components/Badges";

const RISK_COLORS = {
  "Low Risk": "#059669",
  "Moderate Risk": "#d97706",
  "High Risk": "#e11d48",
};

export function DashboardPage({ summary, loading, onRefresh, onInspectStudent, onNavigate }) {
  if (loading && !summary) {
    return <div className="card">Loading dashboard analytics from SQLite...</div>;
  }

  if (!summary) {
    return <div className="card">Unable to load dashboard summary.</div>;
  }

  const { kpis, score_distribution, risk_breakdown, scatter_sample, at_risk_watchlist, model_metrics } =
    summary;

  const topFeatures = (model_metrics?.feature_importances || []).slice(0, 7);

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">Academic Performance Overview</h1>
          <p className="page-subtitle">
            Real-time AI forecasts across {kpis.total_students} students stored in SQLite
          </p>
        </div>
        <div style={{ display: "flex", gap: 10 }}>
          <button className="btn btn-secondary" onClick={onRefresh} disabled={loading}>
            <RefreshCw size={15} />
            Refresh
          </button>
          <button className="btn btn-primary" onClick={() => onNavigate("predictor")}>
            <BrainCircuit size={15} />
            Open AI Predictor
          </button>
        </div>
      </div>

      <div className="kpi-grid">
        <div className="kpi-card">
          <div>
            <div className="kpi-label">Total Students</div>
            <div className="kpi-value tabular-nums">{kpis.total_students}</div>
            <div className="kpi-meta">Avg attendance: {kpis.avg_attendance}%</div>
          </div>
          <div className="kpi-icon" style={{ background: "#eef2ff", color: "#4f46e5" }}>
            <Users size={20} />
          </div>
        </div>

        <div className="kpi-card">
          <div>
            <div className="kpi-label">Avg Predicted Score</div>
            <div className="kpi-value tabular-nums">{kpis.avg_predicted_score}</div>
            <div className="kpi-meta">Projected pass rate: {kpis.pass_rate_pct}%</div>
          </div>
          <div className="kpi-icon" style={{ background: "#d1fae5", color: "#059669" }}>
            <Award size={20} />
          </div>
        </div>

        <div className="kpi-card">
          <div>
            <div className="kpi-label">High-Risk Students</div>
            <div className="kpi-value tabular-nums" style={{ color: "var(--rose)" }}>
              {kpis.at_risk_count}
            </div>
            <div className="kpi-meta">Score &lt; 55 or pass prob &lt; 60%</div>
          </div>
          <div className="kpi-icon" style={{ background: "#ffe4e6", color: "#e11d48" }}>
            <AlertTriangle size={20} />
          </div>
        </div>

        <div className="kpi-card">
          <div>
            <div className="kpi-label">AI Model R² Score</div>
            <div className="kpi-value tabular-nums">{model_metrics?.r2_score}</div>
            <div className="kpi-meta">
              {model_metrics?.model_name} • {model_metrics?.classification_accuracy}% pass acc
            </div>
          </div>
          <div className="kpi-icon" style={{ background: "#fef3c7", color: "#d97706" }}>
            <BrainCircuit size={20} />
          </div>
        </div>
      </div>

      <div className="charts-grid-2">
        <div className="card">
          <div className="card-header">
            <div>
              <h3 className="card-title">Predicted Final Score Distribution</h3>
              <p className="card-desc">Student counts across score bands (0–100)</p>
            </div>
          </div>
          <div style={{ width: "100%", height: 260 }}>
            <ResponsiveContainer>
              <BarChart data={score_distribution} margin={{ top: 8, right: 12, left: -12, bottom: 0 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" vertical={false} />
                <XAxis dataKey="range" tick={{ fontSize: 12, fill: "#64748b" }} />
                <YAxis tick={{ fontSize: 12, fill: "#64748b" }} />
                <Tooltip />
                <Bar dataKey="count" name="Students" fill="#4f46e5" radius={[8, 8, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="card">
          <div className="card-header">
            <div>
              <h3 className="card-title">Cohort Risk Breakdown</h3>
              <p className="card-desc">Distribution across Low, Moderate, and High Risk</p>
            </div>
          </div>
          <div style={{ width: "100%", height: 260, display: "flex", alignItems: "center" }}>
            <ResponsiveContainer>
              <PieChart>
                <Pie
                  data={risk_breakdown}
                  dataKey="count"
                  nameKey="risk_level"
                  cx="50%"
                  cy="50%"
                  innerRadius={58}
                  outerRadius={92}
                  paddingAngle={4}
                  label={({ risk_level, count }) => `${risk_level}: ${count}`}
                >
                  {risk_breakdown.map((entry) => (
                    <Cell
                      key={entry.risk_level}
                      fill={RISK_COLORS[entry.risk_level] || "#64748b"}
                    />
                  ))}
                </Pie>
                <Tooltip />
              </PieChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="card">
          <div className="card-header">
            <div>
              <h3 className="card-title">Attendance vs. Predicted Score</h3>
              <p className="card-desc">Sampled student cohort colored by risk level</p>
            </div>
          </div>
          <div style={{ width: "100%", height: 260 }}>
            <ResponsiveContainer>
              <ScatterChart margin={{ top: 10, right: 16, left: -12, bottom: 5 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis
                  type="number"
                  dataKey="attendance_rate"
                  name="Attendance"
                  unit="%"
                  domain={[40, 100]}
                  tick={{ fontSize: 12, fill: "#64748b" }}
                />
                <YAxis
                  type="number"
                  dataKey="predicted_score"
                  name="Predicted Score"
                  domain={[20, 100]}
                  tick={{ fontSize: 12, fill: "#64748b" }}
                />
                <ZAxis range={[45, 45]} />
                <Tooltip cursor={{ strokeDasharray: "3 3" }} />
                {["Low Risk", "Moderate Risk", "High Risk"].map((level) => (
                  <Scatter
                    key={level}
                    name={level}
                    data={scatter_sample.filter((d) => d.risk_level === level)}
                    fill={RISK_COLORS[level]}
                    fillOpacity={0.75}
                  />
                ))}
              </ScatterChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="card">
          <div className="card-header">
            <div>
              <h3 className="card-title">Top AI Feature Importances</h3>
              <p className="card-desc">Permutation importance across test evaluation</p>
            </div>
          </div>
          <div style={{ width: "100%", height: 260 }}>
            <ResponsiveContainer>
              <BarChart
                data={topFeatures}
                layout="vertical"
                margin={{ top: 5, right: 20, left: 30, bottom: 5 }}
              >
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" horizontal={false} />
                <XAxis type="number" unit="%" tick={{ fontSize: 12, fill: "#64748b" }} />
                <YAxis
                  type="category"
                  dataKey="label"
                  width={135}
                  tick={{ fontSize: 12, fill: "#334155" }}
                />
                <Tooltip formatter={(val) => `${val}%`} />
                <Bar dataKey="importance" name="Importance" fill="#0ea5e9" radius={[0, 6, 6, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      <div className="card">
        <div className="card-header">
          <div>
            <h3 className="card-title">Priority Intervention Watchlist</h3>
            <p className="card-desc">Students with the lowest predicted scores requiring early support</p>
          </div>
          <button className="btn btn-secondary btn-sm" onClick={() => onNavigate("students")}>
            View All Students
          </button>
        </div>

        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Student</th>
                <th>Grade</th>
                <th>Attendance</th>
                <th>Study Hrs/Wk</th>
                <th>Midterm</th>
                <th>Predicted Score</th>
                <th>Pass Prob</th>
                <th>Risk</th>
                <th></th>
              </tr>
            </thead>
            <tbody>
              {at_risk_watchlist.map((s) => (
                <tr key={s.id}>
                  <td>
                    <div style={{ fontWeight: 600 }}>{s.full_name}</div>
                    <div style={{ fontSize: 12, color: "var(--text-muted)" }}>{s.student_code}</div>
                  </td>
                  <td>{s.grade_level}</td>
                  <td className="tabular-nums">{s.attendance_rate}%</td>
                  <td className="tabular-nums">{s.study_hours_per_week}h</td>
                  <td className="tabular-nums">{s.midterm_score}</td>
                  <td className="tabular-nums" style={{ fontWeight: 700, color: "var(--rose)" }}>
                    {s.predicted_score.toFixed(1)}
                  </td>
                  <td className="tabular-nums">{s.pass_probability.toFixed(1)}%</td>
                  <td>
                    <RiskBadge riskLevel={s.risk_level} />
                  </td>
                  <td>
                    <button
                      className="btn btn-secondary btn-sm"
                      onClick={() => onInspectStudent(s.id)}
                    >
                      <Eye size={14} /> Inspect
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}

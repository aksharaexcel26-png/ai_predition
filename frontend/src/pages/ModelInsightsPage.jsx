import React, { useState } from "react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { Database, RefreshCw, RotateCcw, ShieldCheck } from "lucide-react";
import { api } from "../api/client";

export function ModelInsightsPage({ summary, onDataChanged }) {
  const [busyAction, setBusyAction] = useState("");
  const [notice, setNotice] = useState(null);

  const metrics = summary?.model_metrics;

  const handleRetrain = async () => {
    setBusyAction("retrain");
    setNotice(null);
    try {
      const res = await api.retrainModel();
      setNotice({
        type: "success",
        text: `Retrained ${res.metrics.model_name} (${res.metrics.model_version}) — R² = ${res.metrics.r2_score}, RMSE = ${res.metrics.rmse}.`,
      });
      if (onDataChanged) await onDataChanged();
    } catch (err) {
      setNotice({ type: "error", text: err.message });
    } finally {
      setBusyAction("");
    }
  };

  const handleResetDemo = async () => {
    if (!window.confirm("Reset SQLite to the clean 400-student synthetic demo dataset?")) return;
    setBusyAction("reset");
    setNotice(null);
    try {
      const res = await api.resetDemoData();
      setNotice({
        type: "success",
        text: `Demo dataset restored (${res.students_seeded} students, ${res.predictions_refreshed} predictions refreshed).`,
      });
      if (onDataChanged) await onDataChanged();
    } catch (err) {
      setNotice({ type: "error", text: err.message });
    } finally {
      setBusyAction("");
    }
  };

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">AI Model &amp; Data Studio</h1>
          <p className="page-subtitle">
            Inspect scikit-learn evaluation metrics, feature weights, and retrain on SQLite records
          </p>
        </div>
        <div style={{ display: "flex", gap: 10, flexWrap: "wrap" }}>
          <button
            className="btn btn-secondary"
            onClick={handleResetDemo}
            disabled={Boolean(busyAction)}
          >
            <RotateCcw size={15} />
            {busyAction === "reset" ? "Resetting..." : "Reset Demo Data"}
          </button>
          <button
            className="btn btn-primary"
            onClick={handleRetrain}
            disabled={Boolean(busyAction)}
          >
            <RefreshCw size={15} />
            {busyAction === "retrain" ? "Retraining Model..." : "Retrain AI Model"}
          </button>
        </div>
      </div>

      {notice && (
        <div className={`alert-banner ${notice.type === "error" ? "alert-error" : "alert-success"}`}>
          <span>{notice.text}</span>
          <button className="btn btn-secondary btn-sm" onClick={() => setNotice(null)}>
            Dismiss
          </button>
        </div>
      )}

      {metrics && (
        <>
          <div className="kpi-grid">
            <div className="kpi-card">
              <div>
                <div className="kpi-label">Selected Model</div>
                <div className="kpi-value" style={{ fontSize: 20 }}>
                  {metrics.model_name}
                </div>
                <div className="kpi-meta">{metrics.model_version}</div>
              </div>
              <div className="kpi-icon" style={{ background: "#eef2ff", color: "#4f46e5" }}>
                <ShieldCheck size={20} />
              </div>
            </div>

            <div className="kpi-card">
              <div>
                <div className="kpi-label">R² Validation Score</div>
                <div className="kpi-value tabular-nums">{metrics.r2_score}</div>
                <div className="kpi-meta">Variance explained (holdout)</div>
              </div>
            </div>

            <div className="kpi-card">
              <div>
                <div className="kpi-label">Error (RMSE / MAE)</div>
                <div className="kpi-value tabular-nums">
                  {metrics.rmse} / {metrics.mae}
                </div>
                <div className="kpi-meta">Points on 0–100 score scale</div>
              </div>
            </div>

            <div className="kpi-card">
              <div>
                <div className="kpi-label">Pass Classifier Acc</div>
                <div className="kpi-value tabular-nums">{metrics.classification_accuracy}%</div>
                <div className="kpi-meta">{metrics.training_samples} labeled SQLite rows</div>
              </div>
              <div className="kpi-icon" style={{ background: "#d1fae5", color: "#059669" }}>
                <Database size={20} />
              </div>
            </div>
          </div>

          <div className="card">
            <div className="card-header">
              <div>
                <h3 className="card-title">Complete Feature Importance Ranking (All 12 Features)</h3>
                <p className="card-desc">
                  Last trained: {new Date(metrics.trained_at).toLocaleString()}
                </p>
              </div>
            </div>
            <div style={{ width: "100%", height: 390 }}>
              <ResponsiveContainer>
                <BarChart
                  data={metrics.feature_importances}
                  layout="vertical"
                  margin={{ top: 6, right: 26, left: 36, bottom: 6 }}
                >
                  <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" horizontal={false} />
                  <XAxis type="number" unit="%" tick={{ fontSize: 12, fill: "#64748b" }} />
                  <YAxis
                    type="category"
                    dataKey="label"
                    width={155}
                    tick={{ fontSize: 12, fill: "#1e293b" }}
                  />
                  <Tooltip formatter={(val) => `${val}%`} />
                  <Bar dataKey="importance" name="Importance" fill="#4f46e5" radius={[0, 6, 6, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>
        </>
      )}
    </div>
  );
}

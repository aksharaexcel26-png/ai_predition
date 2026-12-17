import React from "react";
import { AlertTriangle, CheckCircle2, ShieldAlert } from "lucide-react";

export function RiskBadge({ riskLevel }) {
  if (riskLevel === "Low Risk") {
    return (
      <span className="badge badge-success">
        <CheckCircle2 size={13} />
        Low Risk
      </span>
    );
  }
  if (riskLevel === "Moderate Risk") {
    return (
      <span className="badge badge-warning">
        <AlertTriangle size={13} />
        Moderate Risk
      </span>
    );
  }
  return (
    <span className="badge badge-danger">
      <ShieldAlert size={13} />
      High Risk
    </span>
  );
}

export function TierBadge({ tier }) {
  const cls =
    tier === "Excellent"
      ? "badge-primary"
      : tier === "Good"
      ? "badge-success"
      : tier === "Average"
      ? "badge-warning"
      : "badge-danger";
  return <span className={`badge ${cls}`}>{tier}</span>;
}

export function ScoreGauge({ score, passProbability, riskLevel }) {
  const clamped = Math.max(0, Math.min(100, Number(score) || 0));
  const radius = 56;
  const circumference = 2 * Math.PI * radius;
  const strokeDashoffset = circumference - (clamped / 100) * circumference;

  const strokeColor =
    riskLevel === "Low Risk"
      ? "#059669"
      : riskLevel === "Moderate Risk"
      ? "#d97706"
      : "#e11d48";

  return (
    <div style={{ display: "flex", alignItems: "center", gap: 20, flexWrap: "wrap" }}>
      <div style={{ position: "relative", width: 140, height: 140 }}>
        <svg width="140" height="140" style={{ transform: "rotate(-90deg)" }}>
          <circle
            cx="70"
            cy="70"
            r={radius}
            fill="none"
            stroke="#e2e8f0"
            strokeWidth="12"
          />
          <circle
            cx="70"
            cy="70"
            r={radius}
            fill="none"
            stroke={strokeColor}
            strokeWidth="12"
            strokeLinecap="round"
            strokeDasharray={circumference}
            strokeDashoffset={strokeDashoffset}
            style={{ transition: "stroke-dashoffset 0.35s ease, stroke 0.25s ease" }}
          />
        </svg>
        <div
          style={{
            position: "absolute",
            inset: 0,
            display: "flex",
            flexDirection: "column",
            alignItems: "center",
            justifyContent: "center",
          }}
        >
          <span className="tabular-nums" style={{ fontSize: 30, fontWeight: 800, lineHeight: 1 }}>
            {clamped.toFixed(1)}
          </span>
          <span style={{ fontSize: 11, color: "#64748b", marginTop: 4 }}>/ 100 Score</span>
        </div>
      </div>

      <div style={{ flex: 1, minWidth: 160 }}>
        <div style={{ fontSize: 12, fontWeight: 600, color: "#64748b", textTransform: "uppercase" }}>
          Pass Probability
        </div>
        <div className="tabular-nums" style={{ fontSize: 24, fontWeight: 800, margin: "4px 0 8px" }}>
          {Number(passProbability || 0).toFixed(1)}%
        </div>
        <div
          style={{
            height: 8,
            borderRadius: 999,
            background: "#e2e8f0",
            overflow: "hidden",
          }}
        >
          <div
            style={{
              height: "100%",
              width: `${Math.max(0, Math.min(100, Number(passProbability) || 0))}%`,
              background: strokeColor,
              transition: "width 0.35s ease",
            }}
          />
        </div>
        <div style={{ marginTop: 10 }}>
          <RiskBadge riskLevel={riskLevel} />
        </div>
      </div>
    </div>
  );
}

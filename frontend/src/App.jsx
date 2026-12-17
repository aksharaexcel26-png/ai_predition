import React, { useCallback, useEffect, useState } from "react";
import { BrainCircuit, Cpu, GraduationCap, LayoutDashboard, Users } from "lucide-react";
import { api } from "./api/client";
import { StudentDetailDrawer } from "./components/StudentDetailDrawer";
import { StudentFormModal } from "./components/StudentFormModal";
import { DashboardPage } from "./pages/DashboardPage";
import { ModelInsightsPage } from "./pages/ModelInsightsPage";
import { PredictorPage } from "./pages/PredictorPage";
import { StudentsPage } from "./pages/StudentsPage";

const NAV_ITEMS = [
  { id: "dashboard", label: "Dashboard", icon: LayoutDashboard },
  { id: "predictor", label: "AI Predictor", icon: BrainCircuit },
  { id: "students", label: "Students", icon: Users },
  { id: "model", label: "Model & Data", icon: Cpu },
];

export default function App() {
  const [page, setPage] = useState("dashboard");
  const [summary, setSummary] = useState(null);
  const [health, setHealth] = useState(null);
  const [loading, setLoading] = useState(true);

  const [drawerStudent, setDrawerStudent] = useState(null);
  const [drawerLoading, setDrawerLoading] = useState(false);

  const [editModalStudent, setEditModalStudent] = useState(null);
  const [savingEdit, setSavingEdit] = useState(false);

  const refreshGlobalData = useCallback(async () => {
    setLoading(true);
    try {
      const [sumData, healthData] = await Promise.all([
        api.getDashboardSummary(),
        api.getHealth(),
      ]);
      setSummary(sumData);
      setHealth(healthData);
    } catch (err) {
      console.error("Failed to fetch dashboard data:", err);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    refreshGlobalData();
  }, [refreshGlobalData]);

  const handleInspectStudent = async (studentId) => {
    setDrawerLoading(true);
    try {
      const detail = await api.getStudent(studentId);
      setDrawerStudent(detail);
    } catch (err) {
      console.error(err);
    } finally {
      setDrawerLoading(false);
    }
  };

  const handleSaveDrawerEdit = async (payload) => {
    if (!editModalStudent) return;
    setSavingEdit(true);
    try {
      const updated = await api.updateStudent(editModalStudent.id, payload);
      setEditModalStudent(null);
      setDrawerStudent(updated);
      await refreshGlobalData();
    } finally {
      setSavingEdit(false);
    }
  };

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="brand">
          <div className="brand-icon">
            <GraduationCap size={21} />
          </div>
          <div>
            <div className="brand-title">EduPredict AI</div>
            <div className="brand-sub">Student Performance ML</div>
          </div>
        </div>

        <nav className="nav-list">
          {NAV_ITEMS.map((item) => {
            const Icon = item.icon;
            return (
              <button
                key={item.id}
                className={`nav-item ${page === item.id ? "active" : ""}`}
                onClick={() => setPage(item.id)}
              >
                <Icon size={18} />
                {item.label}
              </button>
            );
          })}
        </nav>

        <div className="sidebar-footer">
          <div style={{ fontWeight: 600, color: "#f8fafc", marginBottom: 4 }}>
            <span className="status-dot" />
            {health ? "API + SQLite Online" : "Connecting..."}
          </div>
          {health && (
            <div>
              {health.students_count} students • {health.model_name}
            </div>
          )}
        </div>
      </aside>

      <main className="main-content">
        {page === "dashboard" && (
          <DashboardPage
            summary={summary}
            loading={loading}
            onRefresh={refreshGlobalData}
            onInspectStudent={handleInspectStudent}
            onNavigate={setPage}
          />
        )}
        {page === "predictor" && <PredictorPage onStudentSaved={refreshGlobalData} />}
        {page === "students" && (
          <StudentsPage
            onInspectStudent={handleInspectStudent}
            onDataChanged={refreshGlobalData}
          />
        )}
        {page === "model" && (
          <ModelInsightsPage summary={summary} onDataChanged={refreshGlobalData} />
        )}
      </main>

      <StudentDetailDrawer
        student={drawerStudent}
        loading={drawerLoading}
        onClose={() => setDrawerStudent(null)}
        onEdit={(student) => setEditModalStudent(student)}
      />

      <StudentFormModal
        open={Boolean(editModalStudent)}
        initialStudent={editModalStudent}
        onClose={() => setEditModalStudent(null)}
        onSave={handleSaveDrawerEdit}
        saving={savingEdit}
      />
    </div>
  );
}

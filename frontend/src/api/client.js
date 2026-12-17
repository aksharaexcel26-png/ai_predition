const API_BASE = "/api";

async function request(path, options = {}) {
  const res = await fetch(`${API_BASE}${path}`, {
    headers: {
      "Content-Type": "application/json",
      ...(options.headers || {}),
    },
    ...options,
  });
  if (!res.ok) {
    let message = `Request failed (${res.status})`;
    try {
      const data = await res.json();
      if (data?.detail) {
        message = typeof data.detail === "string" ? data.detail : JSON.stringify(data.detail);
      }
    } catch {
      // ignore non-json error body
    }
    throw new Error(message);
  }
  return res.json();
}

export const api = {
  getHealth: () => request("/health"),
  getDashboardSummary: () => request("/dashboard/summary"),
  listStudents: (params = {}) => {
    const query = new URLSearchParams();
    Object.entries(params).forEach(([k, v]) => {
      if (v !== undefined && v !== null && v !== "") {
        query.set(k, String(v));
      }
    });
    return request(`/students?${query.toString()}`);
  },
  getStudent: (id) => request(`/students/${id}`),
  createStudent: (payload) =>
    request("/students", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  updateStudent: (id, payload) =>
    request(`/students/${id}`, {
      method: "PUT",
      body: JSON.stringify(payload),
    }),
  deleteStudent: (id) =>
    request(`/students/${id}`, {
      method: "DELETE",
    }),
  predictPerformance: (payload) =>
    request("/predict", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  retrainModel: () =>
    request("/model/retrain", {
      method: "POST",
    }),
  resetDemoData: () =>
    request("/demo/reset", {
      method: "POST",
    }),
};

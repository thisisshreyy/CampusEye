const API_BASE = import.meta.env.VITE_API_URL || "/api";

async function request(path, options = {}) {
  const token = sessionStorage.getItem("campuseye_access_token");
  const headers = new Headers(options.headers || {});
  if (token) headers.set("Authorization", `Bearer ${token}`);
  const controller = new AbortController();
  const timeout = options.timeout ?? 30000;
  const timeoutId = setTimeout(() => controller.abort(), timeout);
  const requestOptions = { ...options, headers, signal: controller.signal };
  delete requestOptions.timeout;
  let response;
  try {
    response = await fetch(`${API_BASE}${path}`, requestOptions);
  } catch (error) {
    if (error?.name === "AbortError") throw new Error("CampusEye API request timed out. Check the backend or network connection.");
    throw new Error(
      "Unable to reach CampusEye API. Start the FastAPI backend and check the API configuration."
    );
  }

  clearTimeout(timeoutId);
  const contentType = response.headers.get("content-type") || "";
  const data = contentType.includes("application/json")
    ? await response.json()
    : await response.text();

  if (response.status === 401 && !path.startsWith("/auth/login")) { sessionStorage.removeItem("campuseye_access_token"); window.dispatchEvent(new Event("campuseye-logout")); }

  if (!response.ok) {
    throw new Error(
      typeof data === "object"
        ? data?.detail || data?.message || `Request failed (${response.status})`
        : data || `Request failed (${response.status})`
    );
  }

  return data;
}

export const api = {
  login: (username, password) => request("/auth/login", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ username, password }) }),
  me: () => request("/auth/me"),
  health: () => request("/health"),
  aiHealth: () => request("/health/ai"),
  students: () => request("/students"),
  classrooms: () => request("/classrooms"),
  createClassroom: (payload) => request("/classrooms", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(payload) }),
  updateClassroom: (id, payload) => request(`/classrooms/${id}`, { method: "PUT", headers: { "Content-Type": "application/json" }, body: JSON.stringify(payload) }),
  deleteClassroom: (id) => request(`/classrooms/${id}`, { method: "DELETE" }),
  analyticsOverview: () => request("/analytics/overview"),
  departmentAnalytics: () => request("/analytics/departments"),
  classroomAnalytics: (id) => request(`/analytics/classrooms/${id}`),
  sessionAnalytics: (id) => request(`/analytics/sessions/${id}`),
  studentAnalytics: (id) => request(`/analytics/students/${id}`),
  student: (id) => request(`/students/${id}`),
  deleteStudent: (id) => request(`/students/${id}`, { method: "DELETE" }),
  studentAttendance: (id) => request(`/students/${id}/attendance`),
  attendance: (params = {}) => {
    const query = new URLSearchParams();
    if (params.date) query.set("attendance_date", params.date);
    if (params.rollNo) query.set("roll_no", params.rollNo);
    const suffix = query.toString() ? `?${query.toString()}` : "";
    return request(`/attendance${suffix}`);
  },
  register: (formData) =>
    request("/students/register", {
      method: "POST",
      body: formData,
    }),
  registerMulti: (formData) => request("/students/register/multi", { method: "POST", body: formData }),
  sessions: () => request("/sessions"),
  sessionFrame: async (id) => {
    const token = sessionStorage.getItem("campuseye_access_token");
    const headers = token ? { Authorization: `Bearer ${token}` } : {};
    const response = await fetch(`${API_BASE}/sessions/${id}/frame`, { headers, cache: "no-store" });
    if (!response.ok) throw new Error(response.status === 503 ? "Waiting for the first camera frame…" : `Could not load camera frame (${response.status})`);
    return response.blob();
  },
  startSession: (classroomId, cameraUrl, studentIds) => request("/sessions", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ classroom_id: Number(classroomId), camera_url: cameraUrl, student_ids: studentIds.map(Number) }) }),
  stopSession: (id) => request(`/sessions/${id}/stop`, { method: "POST" }),
  sessionAttendance: (id) => request(`/sessions/${id}/attendance`),
  sessionEvents: (id) => request(`/sessions/${id}/events`),
  recognize: (blob, classroomId) => {
    const formData = new FormData();
    formData.append("file", blob, "attendance.jpg");
    return request(`/attendance/recognize${classroomId ? `?classroom_id=${classroomId}` : ""}`, {
      method: "POST",
      body: formData,
    });
  },
  verifyAdmin: (adminToken) =>
    request("/admin/verify", {
      headers: adminToken ? { "X-Admin-Token": adminToken } : {},
    }),
  clearStudents: (adminToken) =>
    request("/admin/students", {
      method: "DELETE",
      headers: adminToken ? { "X-Admin-Token": adminToken } : {},
    }),
};

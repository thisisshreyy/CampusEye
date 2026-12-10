const API_BASE = import.meta.env.VITE_API_URL || "/api";
const DEFAULT_TIMEOUT_MS = 65000;

let wakePromise = null;

/** Ping /health/ready so sleeping free-tier backends wake up before form submit. */
export function wakeBackend() {
  if (wakePromise) return wakePromise;
  const controller = new AbortController();
  const timeoutId = setTimeout(() => controller.abort(), DEFAULT_TIMEOUT_MS);
  wakePromise = fetch(`${API_BASE}/health/ready`, {
    method: "GET",
    cache: "no-store",
    signal: controller.signal,
  })
    .then((res) => res.ok)
    .catch(() => false)
    .finally(() => {
      clearTimeout(timeoutId);
      wakePromise = null;
    });
  return wakePromise;
}

async function request(path, options = {}, retried = false) {
  const token = sessionStorage.getItem("campuseye_access_token");
  const headers = new Headers(options.headers || {});
  if (token) headers.set("Authorization", `Bearer ${token}`);
  const controller = new AbortController();
  const timeout = options.timeout ?? DEFAULT_TIMEOUT_MS;
  const timeoutId = setTimeout(() => controller.abort(), timeout);
  const requestOptions = { ...options, headers, signal: controller.signal };
  delete requestOptions.timeout;
  let response;
  try {
    response = await fetch(`${API_BASE}${path}`, requestOptions);
  } catch (error) {
    clearTimeout(timeoutId);
    if (!retried && error?.name !== "AbortError" && !path.startsWith("/health")) {
      const awake = await wakeBackend();
      if (awake) return request(path, options, true);
    }
    if (error?.name === "AbortError") {
      throw new Error("CampusEye API request timed out. If the server is waking up from sleep, please wait a moment and try again.");
    }
    throw new Error(
      "Unable to reach CampusEye API. If the free-tier server is still waking up (~30–60s), wait a few seconds and retry."
    );
  } finally {
    clearTimeout(timeoutId);
  }

  const contentType = response.headers.get("content-type") || "";
  if (
    !retried
    && !path.startsWith("/health")
    && (response.status === 502 || response.status === 504 || (response.status === 503 && !contentType.includes("application/json")))
  ) {
    const awake = await wakeBackend();
    if (awake) return request(path, options, true);
  }

  if (response.status === 401 && !path.startsWith("/auth/login")) {
    sessionStorage.removeItem("campuseye_access_token");
    window.dispatchEvent(new Event("campuseye-logout"));
  }

  // API endpoints return JSON. A successful HTML response usually indicates
  // a proxy redirect or an offline app-shell fallback, not valid application data.
  if (!contentType.includes("application/json")) {
    throw new Error(`The API returned an unexpected response for ${path} (HTTP ${response.status}). Check the backend and API proxy connection, then retry.`);
  }

  let data;
  try {
    data = await response.json();
  } catch {
    throw new Error(`The API returned invalid JSON for ${path}. Please retry.`);
  }

  if (!response.ok) {
    const detail = data?.detail || data?.message;
    const message = Array.isArray(detail)
      ? detail.map((item) => item.msg || "Invalid request").join("; ")
      : typeof detail === "string" ? detail : `Request failed (${response.status})`;
    throw new Error(message);
  }

  return data;
}

/** Validate collection responses before React stores or renders their values. */
async function requestList(path) {
  const data = await request(path);
  if (!Array.isArray(data)) {
    throw new Error(`The API returned an invalid list for ${path}. Please retry or check the backend version.`);
  }
  return data;
}

export const api = {
  login: (username, password, role) => request("/auth/login", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ username, password, role }) }),
  registerAccount: (payload) => request("/auth/register", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(payload) }),
  approveTeacher: (id, status) => request(`/accounts/${id}/approval`, { method: "PUT", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ status }) }),
  teachingOptions: () => request("/teaching/options"),
  me: () => request("/auth/me"),
  health: () => request("/health"),
  aiHealth: () => request("/health/ai"),
  students: () => requestList("/students"),
  classrooms: () => requestList("/classrooms"),
  createClassroom: (payload) => request("/classrooms", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(payload) }),
  updateClassroom: (id, payload) => request(`/classrooms/${id}`, { method: "PUT", headers: { "Content-Type": "application/json" }, body: JSON.stringify(payload) }),
  deleteClassroom: (id) => request(`/classrooms/${id}`, { method: "DELETE" }),
  analyticsOverview: () => request("/analytics/overview"),
  departmentAnalytics: () => requestList("/analytics/departments"),
  classroomAnalytics: (id) => request(`/analytics/classrooms/${id}`),
  sessionAnalytics: (id) => request(`/analytics/sessions/${id}`),
  studentAnalytics: (id) => request(`/analytics/students/${id}`),
  student: (id) => request(`/students/${id}`),
  deleteStudent: (id) => request(`/students/${id}`, { method: "DELETE" }),
  studentAttendance: (id) => requestList(`/students/${id}/attendance`),
  attendance: (params = {}) => {
    const query = new URLSearchParams();
    if (params.date) query.set("attendance_date", params.date);
    if (params.rollNo) query.set("roll_no", params.rollNo);
    const suffix = query.toString() ? `?${query.toString()}` : "";
    return requestList(`/attendance${suffix}`);
  },
  registerStudentAccount: (formData) => request("/auth/register/student", { method: "POST", body: formData, timeout: 120000 }),
  registerStudent: (formData) =>
    request("/students/register", {
      method: "POST",
      body: formData,
    }),
  registerMulti: (formData) => request("/students/register/multi", { method: "POST", body: formData }),
  sections: () => requestList("/sections"),
  cameras: () => requestList("/cameras"),
  saveSection: (payload, id) => request(`/sections${id ? `/${id}` : ""}`, { method: id ? "PUT" : "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(payload) }),
  saveCamera: (payload, id) => request(`/cameras${id ? `/${id}` : ""}`, { method: id ? "PUT" : "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(payload) }),
  accounts: () => requestList("/accounts"),
  deleteAccount: (id) => request(`/accounts/${id}`, { method: "DELETE" }),
  consent: (id, consent) => request(`/students/${id}/consent`, { method: "PUT", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ consent }) }),
  createAccount: (payload) => request("/accounts", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(payload) }),
  portal: async () => {
    const data = await request("/portal");
    if (!Array.isArray(data?.records) || !data?.analytics) throw new Error("The API returned invalid student portal data.");
    return data;
  },
  review: (id, studentId, status, reason) => request(`/sessions/${id}/review/${studentId}`, { method: "PUT", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ status, reason }) }),
  approve: (id) => request(`/sessions/${id}/approve`, { method: "POST" }),
  reviews: (id) => requestList(`/sessions/${id}/reviews`),
  deviceReviews: () => requestList("/reviews/device"),
  reviewDevice: (id, status, reason) => request(`/reviews/device/${id}`, { method: "PUT", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ status, reason }) }),
  sessions: () => requestList("/sessions"),
  sessionFrame: async (id) => {
    const token = sessionStorage.getItem("campuseye_access_token");
    const headers = token ? { Authorization: `Bearer ${token}` } : {};
    const response = await fetch(`${API_BASE}/sessions/${id}/frame`, { headers, cache: "no-store" });
    if (!response.ok) throw new Error(response.status === 503 ? "Waiting for the first camera frame…" : `Could not load camera frame (${response.status})`);
    return response.blob();
  },
  startDeviceLecture: (classroomId, sectionId, durationMinutes) => request("/sessions/device", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ classroom_id: Number(classroomId), section_id: Number(sectionId), duration_minutes: Number(durationMinutes) }) }),
  uploadLectureFrame: (id, blob) => {
    const data = new FormData(); data.append("file", blob, "lecture-frame.jpg");
    return request(`/sessions/device/${id}/frame`, { method: "POST", body: data, timeout: 20000 });
  },
  startSession: (classroomId, cameraUrl, studentIds, sectionId, cameraId) => request("/sessions", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ classroom_id: Number(classroomId), section_id: Number(sectionId), camera_id: cameraId ? Number(cameraId) : null, camera_url: cameraUrl || null }) }),
  stopSession: (id) => request(`/sessions/${id}/stop`, { method: "POST" }),
  sessionAttendance: async (id) => {
    const data = await request(`/sessions/${id}/attendance`);
    if (!Array.isArray(data?.records)) throw new Error("The API returned invalid session attendance records.");
    return data;
  },
  downloadSessionExcel: async (id, filename) => {
    const token = sessionStorage.getItem("campuseye_access_token");
    const headers = {};
    if (token) headers["Authorization"] = `Bearer ${token}`;
    const res = await fetch(`${API_BASE}/sessions/${id}/export/excel`, { headers });
    if (!res.ok) throw new Error("Could not download session Excel sheet.");
    const blob = await res.blob();
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = filename || `Attendance_Session_${id}.xlsx`;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);
  },
  downloadAllSessionsExcel: async (filename) => {
    const token = sessionStorage.getItem("campuseye_access_token");
    const headers = {};
    if (token) headers["Authorization"] = `Bearer ${token}`;
    const res = await fetch(`${API_BASE}/sessions/export/excel`, { headers });
    if (!res.ok) throw new Error("Could not download all lectures Excel sheet.");
    const blob = await res.blob();
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = filename || "CampusEye_Attendance_All_Lectures.xlsx";
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);
  },
  sessionEvents: (id) => requestList(`/sessions/${id}/events`),
  recognize: (blob, classroomId, sectionId) => {
    const formData = new FormData();
    formData.append("file", blob, "attendance.jpg");
    const params = new URLSearchParams();
    if (classroomId) params.set("classroom_id", classroomId);
    if (sectionId) params.set("section_id", sectionId);
    const query = params.toString() ? `?${params.toString()}` : "";
    return request(`/attendance/recognize${query}`, {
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
  teacherAnalytics: (username) => request(`/analytics/teacher/${encodeURIComponent(username)}`),
  teachersOverview: () => requestList("/analytics/teachers"),
  adminStudentDetail: (id) => request(`/analytics/admin/students/${id}`),
  studentCourseAnalytics: (id) => requestList(`/analytics/students/${id}/courses`),
  timetable: () => requestList("/timetable"),
};

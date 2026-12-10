import React, { useEffect, useRef, useState } from "react";
import { api, wakeBackend } from "./api";
import {
  DonutChart,
  BarChart,
  SessionAttendanceChart,
  ProgressRing,
  CriteriaAnalyzer,
  CollegeTimetableGrid,
} from "./components/Charts";
import ThemeSwitcher from "./components/ThemeSwitcher";
import {
  CampusAnalyticsPage,
  CollegeTimetablePage,
  TeacherDetailModal,
  StudentDetailModal,
  TeacherAnalyticsDashboard,
  StudentWorkspace,
} from "./components/AnalyticsViews";

const navItems = [
  ["dashboard", "Dashboard", "⌂"],
  ["analytics", "Campus Analytics", "↗"],
  ["timetable", "College Timetable", "▦"],
  ["register", "Register Student", "+"],
  ["students", "Students", "☷"],
  ["attendance", "Mark Attendance", "◉"],
  ["review", "Teacher Review", "✓"],
  ["classrooms", "Classrooms", "▦"],
  ["reports", "Reports", "▤"],
  ["academic", "Courses & Cameras", "▦"],
  ["admin", "Admin", "⚙"],
];

function EyeLogo() {
  return <svg viewBox="0 0 64 40" aria-hidden="true" focusable="false">
    <path d="M4 20C13 8 23 3 32 3s19 5 28 17c-9 12-19 17-28 17S13 32 4 20Z" />
    <circle cx="32" cy="20" r="8.5" />
    <circle cx="32" cy="20" r="2.5" />
  </svg>;
}

function BellIcon() {
  return <svg viewBox="0 0 24 24" aria-hidden="true" focusable="false">
    <path d="M18 9a6 6 0 0 0-12 0c0 7-3 7-3 9h18c0-2-3-2-3-9" />
    <path d="M10 21h4" />
  </svg>;
}

function UserIcon() {
  return <svg viewBox="0 0 24 24" aria-hidden="true" focusable="false">
    <circle cx="12" cy="8" r="3.5" />
    <path d="M5 20c.8-3.3 3.1-5 7-5s6.2 1.7 7 5" />
  </svg>;
}

function App() {
  const [role, setRole] = useState("");
  const [page, setPage] = useState("dashboard");
  const [students, setStudents] = useState([]);
  const [attendance, setAttendance] = useState([]);
  const [loading, setLoading] = useState(true);
  const [notice, setNotice] = useState(null);
  const [overview, setOverview] = useState(null);
  const [departments, setDepartments] = useState([]);
  const [classrooms, setClassrooms] = useState([]);
  const [authenticated, setAuthenticated] = useState(() => Boolean(sessionStorage.getItem("campuseye_access_token")));
  const [accountOpen, setAccountOpen] = useState(false);
  const [notificationsOpen, setNotificationsOpen] = useState(false);
  const [username, setUsername] = useState(() => sessionStorage.getItem("campuseye_username") || "Admin");

  const refreshData = async () => {
    setLoading(true);
    try {
      // Refresh each panel independently. An analytics outage must not hide a
      // student who was already saved successfully by the enrollment endpoint.
      const results = await Promise.allSettled([
        api.students(),
        api.attendance(),
        api.analyticsOverview(),
        api.departmentAnalytics(),
        api.classrooms(),
      ]);
      const setters = [setStudents, setAttendance, setOverview, setDepartments, setClassrooms];
      const errors = [];
      results.forEach((result, index) => {
        if (result.status === "fulfilled") setters[index](result.value);
        else errors.push(result.reason.message);
      });
      if (errors.length) {
        setNotice((current) => ({
          type: "error",
          text: (current?.type === "success" ? `${current.text} ` : "")
            + "Some dashboard data could not refresh: " + errors.join("; "),
        }));
      }
    } catch (error) {
      setNotice({ type: "error", text: error.message });
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    const logout = () => { setRole(""); setAuthenticated(false); };
    window.addEventListener("campuseye-logout", logout);
    return () => window.removeEventListener("campuseye-logout", logout);
  }, []);

  useEffect(() => {
    if (!authenticated) return;
    let active = true;
    api.me()
      .then((user) => {
        if (!active) return;
        const resolvedUsername = user.username || "Admin";
        setRole(user.role);
        if (user.role === "admin") refreshData();
        setUsername(resolvedUsername);
        sessionStorage.setItem("campuseye_username", resolvedUsername);
      })
      .catch(() => {
        if (!active) return;
        sessionStorage.removeItem("campuseye_access_token");
        setRole("");
        setAuthenticated(false);
      });
    return () => { active = false; };
  }, [authenticated]);

  if (!authenticated) return <LoginPage onLogin={() => { setRole(""); setAuthenticated(true); }} />;
  if (!role) return <p role="status">Loading your account…</p>;
  if (!["admin", "teacher", "student"].includes(role)) return <p role="alert">This account has an unsupported role. Contact your administrator.</p>;
  if (role !== "admin") return <RoleWorkspace role={role} username={username} onLogout={() => { sessionStorage.removeItem("campuseye_access_token"); setAuthenticated(false); }} />;

  const navigate = (nextPage) => {
    setNotice(null);
    setPage(nextPage);
    setAccountOpen(false);
    setNotificationsOpen(false);
  };

  const signOut = () => {
    sessionStorage.removeItem("campuseye_access_token");
    sessionStorage.removeItem("campuseye_username");
    setAccountOpen(false);
    setNotificationsOpen(false);
    setAuthenticated(false);
  };

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <button className="brand brand-button" type="button" onClick={() => navigate("dashboard")} aria-label="Go to dashboard">
          <div className="brand-mark">CE</div>
          <div>
            <strong>CampusEye</strong>
            <span>Attendance Management</span>
          </div>
        </button>
        <nav>
          <p className="nav-label">MAIN MENU</p>
          {navItems.map(([id, label, icon]) => (
            <button key={id} className={`nav-item ${page === id ? "active" : ""}`} onClick={() => navigate(id)}>
              <span>{icon}</span>{label}
            </button>
          ))}
        </nav>
        <div className="sidebar-footer">
          <span className="status-dot" /> System online
          <small>Campus attendance management</small>
        </div>
      </aside>

      <main className="main-content">
        <header className="topbar">
          <div>
            <p className="eyebrow">CampusEye: An Intelligent Attendance and Classroom Monitoring Ecosystem</p>
            <h1>{navItems.find(([id]) => id === page)?.[1]}</h1>
          </div>
          <div className="topbar-actions">
            <button
              className="icon-button notification-button"
              type="button"
              aria-label="Notifications"
              aria-expanded={notificationsOpen}
              onClick={() => { setNotificationsOpen((open) => !open); setAccountOpen(false); }}
            >
              <BellIcon />
              {notice && <span className="notification-badge" />}
            </button>

            <ThemeSwitcher />

            <button className="refresh-button" onClick={refreshData} disabled={loading}>
              {loading ? "Refreshing…" : "↻ Refresh"}
            </button>

            <div className="account-menu">
              <button
                className="account-button"
                type="button"
                aria-label="Open account menu"
                aria-expanded={accountOpen}
                onClick={() => { setAccountOpen((open) => !open); setNotificationsOpen(false); }}
              >
                <span className="account-avatar">{username.charAt(0).toUpperCase()}</span>
                <span className="account-copy"><strong>{username}</strong><small>Administrator</small></span>
                <span className="account-chevron">⌄</span>
              </button>

              {accountOpen && (
                <div className="account-dropdown">
                  <div className="account-dropdown-head">
                    <span className="account-avatar large">{username.charAt(0).toUpperCase()}</span>
                    <div><strong>{username}</strong><span>Administrator</span></div>
                  </div>
                  <div className="account-dropdown-divider" />
                  <button type="button" onClick={() => setAccountOpen(false)}><UserIcon /> Account</button>
                  <button type="button" onClick={signOut}><span className="dropdown-icon">↪</span> Sign out</button>
                </div>
              )}
            </div>

            {notificationsOpen && (
              <div className="notifications-dropdown">
                <div className="dropdown-title">
                  <div><strong>Notifications</strong><span>System updates and activity</span></div>
                  {notice && <button type="button" onClick={() => setNotice(null)}>Clear</button>}
                </div>
                <div className="notification-list">
                  {notice ? (
                    <div className={`notification-item ${notice.type}`}>
                      <span className="notification-icon">{notice.type === "error" ? "!" : "✓"}</span>
                      <div><strong>{notice.type === "error" ? "Action needs attention" : "Action completed"}</strong><span>{notice.text}</span></div>
                    </div>
                  ) : (
                    <div className="notification-empty">
                      <BellIcon />
                      <strong>No new notifications</strong>
                      <span>You're all caught up.</span>
                    </div>
                  )}
                </div>
              </div>
            )}
          </div>
        </header>

        {notice && (
          <div className={`notice ${notice.type}`}>
            <span>{notice.type === "error" ? "!" : "✓"}</span>
            {notice.text}
            <button onClick={() => setNotice(null)}>×</button>
          </div>
        )}

        {page === "dashboard" && <Dashboard students={students} attendance={attendance} loading={loading} overview={overview} departments={departments} onNavigate={navigate} />}
        {page === "analytics" && <CampusAnalyticsPage students={students} departments={departments} overview={overview} onNavigate={navigate} />}
        {page === "timetable" && <CollegeTimetablePage />}
        {page === "attendance" && <AttendancePage classrooms={classrooms} students={students} onReview={() => navigate("review")} onSetupCourses={() => navigate("academic")} onResult={(result) => { setNotice({ type: result.ok ? "success" : "error", text: result.message }); refreshData(); }} />}
        {page === "review" && <TeacherReviewPage onChanged={refreshData} />}
        {page === "classrooms" && <ClassroomsPage classrooms={classrooms} onChanged={refreshData} />}
        {page === "register" && <RegisterPage onRegistered={(message) => { setNotice({ type: "success", text: message }); refreshData(); setPage("students"); }} onError={(message) => setNotice({ type: "error", text: message })} />}
        {page === "students" && <StudentsPage students={students} attendance={attendance} onChanged={refreshData} />}
        {page === "reports" && <ReportsPage attendance={attendance} students={students} loading={loading} />}
        {page === "academic" && <AcademicPage students={students} classrooms={classrooms} />}
        {page === "admin" && <AdminPage onDataChanged={refreshData} />}
      </main>
    </div>
  );
}

function Dashboard({ students, attendance, loading, overview, departments, onNavigate }) {
  const today = new Date().toLocaleDateString("en-CA");
  const todayRecords = attendance.filter((record) => record.attendance_date === today && record.status === "present");
  const presentIds = new Set(todayRecords.map((record) => record.student_id));
  const percentage = students.length ? Math.round((presentIds.size / students.length) * 100) : 0;

  return <>
    <section className="hero-card">
      <div>
        <span className="pill">TODAY</span>
        <h2>Good morning.</h2>
        <p>Keep track of attendance, students, classrooms, and daily sessions from one place.</p>
        <div className="hero-actions" style={{ marginTop: 18 }}>
          <button className="primary-button" onClick={() => onNavigate("attendance")}>Start Attendance →</button>
          <button className="secondary-button" onClick={() => onNavigate("register")}>Register Student</button>
        </div>
      </div>
      <div className="hero-orb"><span>CE</span></div>
    </section>

    <section className="stat-grid">
      <StatCard label="Registered Students" value={loading ? "—" : students.length} icon="◌" />
      <StatCard label="Present Today" value={loading ? "—" : presentIds.size} icon="✓" />
      <StatCard label="Attendance Rate" value={loading ? "—" : `${percentage}%`} icon="↗" />
      <StatCard label="Attendance Records" value={loading ? "—" : attendance.length} icon="▤" />
    </section>

    <section className="content-grid">
      <div className="panel">
        <div className="panel-heading"><div><span className="eyebrow">TODAY</span><h3>Recent attendance</h3></div><span className="count-badge">{todayRecords.length}</span></div>
        {todayRecords.length === 0 ? <EmptyState text="No attendance has been marked today." /> : <div className="record-list">{todayRecords.slice(0, 6).map((record) => <AttendanceRow key={record.id} record={record} />)}</div>}
      </div>
      <div className="panel quick-panel">
        <span className="eyebrow">OVERVIEW</span><h3>Attendance at a glance</h3>
        <p>Use the sections on the left to manage students, classrooms, attendance, and reports.</p>
        <div className="quick-item"><b>Students</b><span>Add new students and review their attendance history.</span></div>
        <div className="quick-item"><b>Classes</b><span>Keep classroom schedules and camera details up to date.</span></div>
        <div className="quick-item"><b>Reports</b><span>Search attendance records and export them when needed.</span></div>
      </div>
    </section>

    <section className="content-grid">
      <div className="panel quick-panel">
        <span className="eyebrow">ATTENDANCE DISTRIBUTION</span>
        <h3>Risk & Compliance Breakdown</h3>
        <DonutChart
          size={160}
          strokeWidth={20}
          centerValue={`${overview?.average_attendance_percentage ?? 0}%`}
          centerLabel="Average"
          data={[
            { label: "Healthy (≥85%)", value: overview?.risk_distribution?.low ?? 0, color: "#22c55e" },
            { label: "Medium (75-84%)", value: overview?.risk_distribution?.medium ?? 0, color: "#f59e0b" },
            { label: "High Risk (<75%)", value: overview?.risk_distribution?.high ?? 0, color: "#ef4444" },
          ]}
        />
        <div style={{ marginTop: 14 }}>
          <button className="secondary-button" style={{ width: "100%" }} onClick={() => onNavigate("analytics")}>
            View Full Campus Analytics →
          </button>
        </div>
      </div>
      <div className="panel quick-panel">
        <span className="eyebrow">DEPARTMENT ANALYTICS</span>
        <h3>Attendance by Department</h3>
        {departments.length === 0
          ? <EmptyState text="Department analytics will appear after students are registered." />
          : <BarChart
              height={160}
              unit="%"
              data={departments.map((d) => ({
                label: d.department,
                sublabel: `${d.student_count} students`,
                value: d.average_attendance_percentage,
                max: 100,
              }))}
            />}
      </div>
    </section>
  </>;
}

function StatCard({ label, value, icon }) { return <div className="stat-card"><div className="stat-icon">{icon}</div><div><span>{label}</span><strong>{value}</strong></div></div>; }
function AttendanceRow({ record }) { return <div className="attendance-row"><div className="avatar">{record.name?.charAt(0)?.toUpperCase() || "?"}</div><div className="row-main"><strong>{record.name}</strong><span>Roll {record.roll_no}</span></div><span className="present-badge">Present</span><time>{new Date(record.marked_at).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })}</time></div>; }

/** Share photo capture and upload controls between admin enrollment and signup. */
function RegisterPage({ onRegistered, onError, account = null, onBusyChange }) {
  const [consent, setConsent] = useState(false);
  const [form, setForm] = useState({ rollNo: "", name: "", department: "", year: "" });
  const [files, setFiles] = useState([]);
  const [previewUrls, setPreviewUrls] = useState([]);
  useEffect(() => {
    const urls = files.map((file) => URL.createObjectURL(file));
    setPreviewUrls(urls);
    return () => urls.forEach((url) => URL.revokeObjectURL(url));
  }, [files]);
  const [cameraActive, setCameraActive] = useState(false);
  const [cameraError, setCameraError] = useState("");
  const [registrationCameras, setRegistrationCameras] = useState([]);
  const [registrationCameraId, setRegistrationCameraId] = useState("");
  const [cameraChooserOpen, setCameraChooserOpen] = useState(false);
  const [busy, setBusy] = useState(false);
  const videoRef = useRef(null);
  const streamRef = useRef(null);

  const captureGuide = [
    { title: "Look straight ahead", detail: "Face the camera naturally. Keep both eyes visible.", short: "Front" },
    { title: "Turn slightly left", detail: "Turn your head about 15–20° to your left. Do not go to a full profile.", short: "Left" },
    { title: "Turn slightly right", detail: "Turn your head about 15–20° to your right. Keep your face clearly visible.", short: "Right" },
    { title: "Look slightly up", detail: "Raise your chin a little while keeping the face inside the frame.", short: "Up" },
    { title: "Look slightly down", detail: "Lower your chin a little. Keep the image sharp and well lit.", short: "Down" },
    { title: "Natural everyday look", detail: "Return to a relaxed front-facing pose with your usual appearance.", short: "Natural" },
    { title: "Optional: appearance variation", detail: "If you normally wear glasses, capture one clear sample with glasses and one without.", short: "Glasses" },
    { title: "Optional: final clear sample", detail: "Take one more well-lit front or slight-angle sample if you want extra coverage.", short: "Extra" },
  ];

  useEffect(() => () => stopCamera(), []);

  const stopCamera = () => {
    if (streamRef.current) {
      streamRef.current.getTracks().forEach((track) => track.stop());
      streamRef.current = null;
    }
    if (videoRef.current) videoRef.current.srcObject = null;
    setCameraActive(false);
  };

  const refreshRegistrationCameras = async () => {
    setCameraError("");
    if (!navigator.mediaDevices?.enumerateDevices) {
      setCameraError("Camera selection is not supported in this browser.");
      return;
    }
    let permissionStream;
    try {
      // Permission allows the browser to return meaningful camera labels.
      try {
        permissionStream = await navigator.mediaDevices.getUserMedia({ video: true, audio: false });
      } catch {
        // Continue so users can still inspect devices and see a useful error if none are available.
      }
      const devices = (await navigator.mediaDevices.enumerateDevices()).filter((device) => device.kind === "videoinput");
      setRegistrationCameras(devices);
      // Registration should default to a physical/local webcam where one is exposed.
      // Do not preserve a prior Phone Link choice when refreshing the device list.
      const regularCamera = devices.find((device) => !/phone link|phone link camera|mobile|connected camera/i.test(device.label));
      const preferred = regularCamera || devices[0];
      setRegistrationCameraId((current) => current && devices.some((device) => device.deviceId === current)
        ? current
        : preferred?.deviceId || "");

      if (!devices.length) setCameraError("No cameras found. Connect or enable a camera, then refresh.");
    } catch (error) {
      setCameraError(error.message || "Could not list available cameras.");
    } finally {
      permissionStream?.getTracks().forEach((track) => track.stop());
    }
  };

  const startCamera = async (requestedDeviceId = registrationCameraId) => {
    setCameraError("");
    if (!navigator.mediaDevices?.getUserMedia) {
      setCameraError("Camera access is not available in this browser.");
      return;
    }
    try {
      stopCamera();
      // Read the latest selector value from the DOM so a just-changed dropdown
      // cannot race React state and accidentally start the previous camera.
      const requestedId = requestedDeviceId || document.getElementById("registration-camera-source")?.value || registrationCameraId;
      let stream;
      if (requestedId) {
        try {
          stream = await navigator.mediaDevices.getUserMedia({
            video: { deviceId: { exact: requestedId }, width: { ideal: 1280 }, height: { ideal: 720 } },
            audio: false,
          });
        } catch (selectionError) {
          // Never silently fall back to Phone Link/another camera when a specific
          // source was selected: tell the user the selected device could not open.
          throw new Error("Could not open the selected camera. Refresh the camera list and select it again. " + selectionError.message);
        }
      } else {
        stream = await navigator.mediaDevices.getUserMedia({
          video: { facingMode: "user", width: { ideal: 1280 }, height: { ideal: 720 } },
          audio: false,
        });
      }
      streamRef.current = stream;
      setCameraActive(true);
      requestAnimationFrame(() => {
        if (videoRef.current) {
          videoRef.current.srcObject = stream;
          videoRef.current.play().catch(() => {});
        }
      });
    } catch (error) {
      setCameraError(error.name === "NotAllowedError"
        ? "Camera permission was denied. Allow camera access in your browser and try again."
        : error.message || "Could not access the camera.");
    }
  };

  const capturePhoto = () => {
    const video = videoRef.current;
    if (!video || video.readyState < 2 || !video.videoWidth) {
      setCameraError("Camera is not ready yet. Wait for the preview and try again.");
      return;
    }
    if (files.length >= captureGuide.length) return;
    const canvas = document.createElement("canvas");
    canvas.width = video.videoWidth;
    canvas.height = video.videoHeight;
    canvas.getContext("2d").drawImage(video, 0, 0, canvas.width, canvas.height);
    canvas.toBlob((blob) => {
      if (!blob) {
        setCameraError("Could not capture the image. Please try again.");
        return;
      }
      setFiles((current) => {
        if (current.length >= captureGuide.length) return current;
        return [...current, new File([blob], "camera-sample-" + (current.length + 1) + ".jpg", { type: "image/jpeg" })];
      });
      setCameraError("");
    }, "image/jpeg", 0.92);
  };

  const chooseFiles = (event) => {
    const selected = Array.from(event.target.files || []);
    if (!selected.length) return;
    setFiles((current) => [...current, ...selected].slice(0, captureGuide.length));
    setCameraError("");
    event.target.value = "";
  };

  const removePhoto = (index) => setFiles((current) => current.filter((_, i) => i !== index));

  const submit = async (event) => {
    event.preventDefault();
    if (files.length < 3 || files.length > captureGuide.length) return;
    setBusy(true);
    onBusyChange?.(true);
    try {
      const data = new FormData();
      data.append("roll_no", form.rollNo);
      data.append("name", form.name);
      data.append("department", form.department);
      data.append("year", form.year);
      data.append("consent", String(consent));
      files.forEach((file) => data.append("files", file));
      if (account) {
        data.append("registration", JSON.stringify({ ...account, role: "student", roll_no: form.rollNo, name: form.name, department: form.department, year: form.year }));
      }
      const result = account ? await api.registerStudentAccount(data) : await api.registerMulti(data);
      if (!result.success) throw new Error(result.message);
      stopCamera();
      onRegistered(account ? result.message : "Student " + result.name + " (" + result.roll_no + ") registered with " + files.length + " face samples.");
      setForm({ rollNo: "", name: "", department: "", year: "" });
      setFiles([]);
    } catch (error) {
      onError(error.message);
    } finally {
      setBusy(false);
      onBusyChange?.(false);
    }
  };

  const currentGuide = captureGuide[Math.min(files.length, 5)];
  const recommendedComplete = files.length >= 6;
  const nextStep = files.length < 6 ? captureGuide[files.length] : null;

  return <section className="form-layout">
    <div className="panel form-panel">
      <div className="panel-heading">
        <div><span className="eyebrow">STUDENT MANAGEMENT</span><h3>{account ? "Your profile & face enrollment" : "Register a student"}</h3></div>
      </div>
      <form onSubmit={submit}><fieldset className="registration-fields" disabled={busy}>
        <div className="field-grid">
          <Field label="Roll number" value={form.rollNo} onChange={(v) => setForm({ ...form, rollNo: v })} placeholder="e.g. 23AETN1121074" required />
          <Field label="Full name" value={form.name} onChange={(v) => setForm({ ...form, name: v })} placeholder="Student name" required />
          <Field label="Department" value={form.department} onChange={(v) => setForm({ ...form, department: v })} placeholder="e.g. ENTC" required />
          <Field label="Year" value={form.year} onChange={(v) => setForm({ ...form, year: v })} placeholder="e.g. Btech" required />
        </div>

        <input
          id="student-photos"
          className="visually-hidden-input"
          type="file"
          accept="image/jpeg,image/png,image/webp"
          multiple
          onChange={chooseFiles}
        />

        <div className="photo-section">
          <div className="photo-section-heading">
            <div>
              <span className="eyebrow">FACE PHOTOS</span>
              <strong>Capture 6 recommended samples</strong>
              <p>Use different natural poses so attendance recognition is more reliable. You can add up to 8 samples.</p>
            </div>
            <div className="registration-camera-picker">
              <label className="field">
                <span>Camera source</span>
                <select id="registration-camera-source" value={registrationCameraId} onChange={(event) => { const nextId = event.target.value; setRegistrationCameraId(nextId); if (cameraActive) startCamera(nextId); }}>
                  {registrationCameras.length === 0 && <option value="">Default device camera</option>}
                  {registrationCameras.map((device, index) => <option key={device.deviceId || index} value={device.deviceId}>{device.label || "Camera " + (index + 1)}</option>)}
                </select>
              </label>
              <button type="button" className="secondary-button" onClick={refreshRegistrationCameras}>↻ Refresh</button>
              <button type="button" className="secondary-button camera-trigger" onClick={async () => { await refreshRegistrationCameras(); setCameraChooserOpen(true); }}>
                <span>◉</span> Choose Camera
              </button>
            </div>
          </div>

          {cameraChooserOpen && <div className="modal-backdrop camera-chooser-backdrop" role="presentation">
            <section className="modal camera-chooser" role="dialog" aria-modal="true" aria-labelledby="registration-camera-title">
              <button type="button" className="modal-close" aria-label="Close camera chooser" onClick={() => setCameraChooserOpen(false)}>×</button>
              <span className="eyebrow">CAMERA SETUP</span>
              <h3 id="registration-camera-title">Which camera do you want to use?</h3>
              <p>Choose the camera for student photo registration. The normal device/laptop camera is selected by default when available.</p>
              <label className="field">
                <span>Available cameras</span>
                <select value={registrationCameraId} onChange={(event) => setRegistrationCameraId(event.target.value)}>
                  {registrationCameras.map((device, index) => <option key={device.deviceId || index} value={device.deviceId}>{device.label || "Camera " + (index + 1)}</option>)}
                </select>
              </label>
              {cameraError && <div className="inline-error">{cameraError}</div>}
              {!registrationCameras.length && <p className="camera-chooser-note">No camera list yet. Allow browser camera permission, then refresh.</p>}
              <div className="camera-chooser-actions">
                <button type="button" className="secondary-button" onClick={refreshRegistrationCameras}>↻ Refresh list</button>
                <button type="button" className="secondary-button" onClick={() => setCameraChooserOpen(false)}>Cancel</button>
                <button type="button" className="primary-button" disabled={!registrationCameraId} onClick={async () => { await startCamera(registrationCameraId); setCameraChooserOpen(false); }}>Use this camera</button>
              </div>
            </section>
          </div>}

          {!cameraActive && <label className="upload-box" htmlFor="student-photos">
            <div className="upload-preview">＋</div>
            <div className="upload-copy">
              <strong>{files.length ? files.length + " samples selected" : "Add face photos"}</strong>
              <span>Click the + to open the file explorer. Add 3–8 clear images.</span>
            </div>
          </label>}

          {cameraActive && <div className="camera-enrollment">
            <div className="capture-guide">
              <div className="capture-guide-progress">
                <span className="eyebrow">CAPTURE GUIDE</span>
                <strong>Sample {Math.min(files.length + 1, 6)} of 6 recommended</strong>
              </div>
              <div className="capture-guide-main">
                <div className="capture-step-icon">{files.length >= 6 ? "✓" : String(files.length + 1)}</div>
                <div>
                  <strong>{files.length >= 6 ? "Recommended set complete" : currentGuide.title}</strong>
                  <span>{files.length >= 6 ? "You have six varied samples. Add optional appearance samples if useful." : currentGuide.detail}</span>
                </div>
              </div>
              <div className="capture-steps">
                {captureGuide.slice(0, 6).map((step, index) => (
                  <div className={"capture-step " + (index < files.length ? "done" : index === files.length ? "current" : "")} key={step.short}>
                    <span>{index < files.length ? "✓" : index + 1}</span>
                    <small>{step.short}</small>
                  </div>
                ))}
              </div>
              <p className="capture-note"><strong>Glasses?</strong> If glasses are part of the student's normal appearance, include at least one clear sample with glasses and one without. This is optional, not a separate requirement.</p>
            </div>

            <div className="camera-enrollment-frame">
              <video ref={videoRef} autoPlay playsInline muted />
              <span className="camera-corner top-left" />
              <span className="camera-corner top-right" />
              <span className="camera-corner bottom-left" />
              <span className="camera-corner bottom-right" />
            </div>
            {cameraError && <div className="inline-error">{cameraError}</div>}
            <div className="camera-actions">
              <button type="button" className="primary-button" onClick={capturePhoto} disabled={files.length >= captureGuide.length}>
                {files.length >= 6 ? "Capture Optional Sample " + (files.length + 1) + "/8" : "Capture " + currentGuide.short + " (" + (files.length + 1) + "/6)"}
              </button>
              <button type="button" className="secondary-button" onClick={stopCamera}>Stop Camera</button>
              <span className="camera-count">{files.length}/8 samples</span>
            </div>
          </div>}

          {!cameraActive && cameraError && <div className="inline-error">{cameraError}</div>}
        </div>

        {files.length > 0 && <div className="sample-strip">
          {files.map((file, index) => <div className="sample-card" key={file.name + "-" + index}>
            <img src={previewUrls[index]} alt={"Enrollment sample " + (index + 1)} />
            <span>{index + 1}</span>
            <button type="button" onClick={() => removePhoto(index)} aria-label={"Remove sample " + (index + 1)}>×</button>
          </div>)}
        </div>}

        <div className="photo-requirement">
          <span>{files.length}/3 minimum · {recommendedComplete ? "6 recommended samples complete" : "6 recommended"}</span>
          <small>Keep the face sharp, well lit, and fully visible. Use modest angles rather than full profiles.</small>
        </div>

        <label><input type="checkbox" checked={consent} onChange={(event) => setConsent(event.target.checked)} required /> {account ? "I consent to biometric enrollment for attendance and understand its purpose, retention, withdrawal and non-biometric attendance alternative." : "Informed biometric consent is documented, including purpose, retention, withdrawal and a non-biometric attendance alternative."}</label>
        <button className="primary-button register-submit" disabled={busy || files.length < 3 || !consent}>
          {busy ? "Validating photos and saving…" : account ? "Create account with face enrollment →" : files.length < 3 ? "Register Student · " + files.length + "/3 samples" : recommendedComplete ? "Register Student →" : "Register with " + files.length + " Samples →"}
        </button>
      </fieldset></form>
    </div>
    <div className="panel tips-panel">
      <span className="eyebrow">ENROLLMENT</span>
      <h3>Photo guidelines</h3>
      <ul>
        <li>Six varied samples are recommended; 3 is the minimum and 8 is the maximum.</li>
        <li>Use front, slight-left, slight-right, slight-up, slight-down, and natural front poses.</li>
        <li>Keep angles modest; avoid full side profiles and extreme head positions.</li>
        <li>If the student normally wears glasses, include one sample with glasses and one without when practical.</li>
        <li>Only one person should appear in each image.</li>
        <li>Avoid blur, heavy shadows, masks, and other strong occlusion.</li>
      </ul>
    </div>
  </section>;
}
function Field({ label, value, onChange, placeholder, required, disabled, type = "text", children }) { return <label className="field"><span>{label}</span>{children ? <select value={value} onChange={(e) => onChange(e.target.value)} required={required} disabled={disabled}>{children}</select> : <input type={type} value={value} onChange={(e) => onChange(e.target.value)} placeholder={placeholder} required={required} disabled={disabled} />}</label>; }

/** Run a rostered lecture from a browser camera or a registered CCTV stream. */
function AttendancePage({ onResult, classrooms, onSetupCourses, onReview }) {
  const [classroomId, setClassroomId] = useState("");
  const [sectionId, setSectionId] = useState("");
  const [sections, setSections] = useState([]);
  const [cameras, setCameras] = useState([]);
  const [cameraId, setCameraId] = useState("");
  const [mode, setMode] = useState("device");
  const [duration, setDuration] = useState(60);
  const [session, setSession] = useState(null);
  const [records, setRecords] = useState([]);
  const [cameraActive, setCameraActive] = useState(false);
  const [devices, setDevices] = useState([]);
  const [deviceId, setDeviceId] = useState("");
  const [remaining, setRemaining] = useState(null);
  const [cctvFrame, setCctvFrame] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [liveFaces, setLiveFaces] = useState([]);
  const [photoFile, setPhotoFile] = useState(null);
  const [photoPreview, setPhotoPreview] = useState("");
  const [photoResults, setPhotoResults] = useState(null);
  const [photoScanning, setPhotoScanning] = useState(false);
  const [showMatrix, setShowMatrix] = useState(false);
  const [localRooms, setLocalRooms] = useState([]);
  const videoRef = useRef(null);
  const overlayCanvasRef = useRef(null);
  const photoCanvasRef = useRef(null);
  const captureCanvasRef = useRef(null);
  const streamRef = useRef(null);
  const endingRef = useRef(false);
  const deadlineRef = useRef(null);
  const running = session?.status === "running";
  const activeClassrooms = localRooms.length ? localRooms : classrooms;
  const room = activeClassrooms.find((item) => String(item.id) === String(classroomId));
  const section = sections.find((item) => String(item.id) === String(sectionId));
  const roomSections = sections.filter((item) => String(item.classroom_id) === String(classroomId));
  const roomCameras = cameras.filter((item) => item.enabled && String(item.classroom_id) === String(classroomId));
  const present = records.filter((item) => ["present", "late"].includes(item.status));

  const closeCamera = () => {
    streamRef.current?.getTracks().forEach((track) => track.stop());
    streamRef.current = null;
    if (videoRef.current) videoRef.current.srcObject = null;
    setCameraActive(false);
    setLiveFaces([]);
    if (overlayCanvasRef.current) {
      const ctx = overlayCanvasRef.current.getContext("2d");
      ctx?.clearRect(0, 0, overlayCanvasRef.current.width, overlayCanvasRef.current.height);
    }
  };
  useEffect(() => () => closeCamera(), []);
  useEffect(() => {
    let active = true;
    Promise.all([api.sections(), api.cameras(), api.sessions(), api.classrooms()]).then(([saved, registered, lectures, roomsList]) => {
      if (!active) return;
      setSections(saved); setCameras(registered);
      if (Array.isArray(roomsList) && roomsList.length > 0) setLocalRooms(roomsList);
      const current = lectures.find((item) => item.status === "running");
      if (current) {
        setSession(current); setClassroomId(String(current.classroom_id)); setSectionId(String(current.section_id)); setMode(current.source === "device" ? "device" : "cctv");
      }
    }).catch((err) => { if (active) setError(err.message); });
    return () => { active = false; };
  }, []);
  useEffect(() => {
    if (!classroomId && classrooms.length === 1) setClassroomId(String(classrooms[0].id));
  }, [classrooms, classroomId]);
  const chooseSection = (value) => {
    setSectionId(value);
    if (!running) { setSession(null); setRecords([]); }
    const saved = sections.find((item) => String(item.id) === String(value));
    if (saved) {
      if (saved.classroom_id && String(saved.classroom_id) !== String(classroomId)) {
        setClassroomId(String(saved.classroom_id));
      }
      const minutes = (time) => Number(time.slice(0, 2)) * 60 + Number(time.slice(3, 5));
      setDuration(Math.max(1, Math.min(480, minutes(saved.end_time) - minutes(saved.start_time))));
    }
  };

  const chooseClassroom = (value) => {
    setClassroomId(value);
    if (!running) { setSession(null); setRecords([]); }
    if (value) {
      const inRoom = sections.filter((item) => String(item.classroom_id) === String(value));
      if (inRoom.length > 0 && (!sectionId || !inRoom.some((s) => String(s.id) === String(sectionId)))) {
        chooseSection(String(inRoom[0].id));
      }
    }
  };

  useEffect(() => {
    if (classroomId && !sectionId) {
      const matching = sections.filter((item) => String(item.classroom_id) === String(classroomId));
      if (matching.length === 1) chooseSection(String(matching[0].id));
    }
  }, [classroomId, sections, sectionId]);

  useEffect(() => {
    if (session?.source !== "device" || session?.status !== "running") { setRemaining(null); return; }
    deadlineRef.current = Date.now() + (session.remaining_seconds ?? 0) * 1000;
    const tick = () => setRemaining(Math.max(0, Math.ceil((deadlineRef.current - Date.now()) / 1000)));
    tick(); const timer = setInterval(tick, 1000);
    return () => clearInterval(timer);
  }, [session?.id, session?.status, session?.remaining_seconds]);

  useEffect(() => {
    if (!session?.id) return;
    let active = true;
    let pending = false;
    const load = async () => {
      if (pending) return;
      pending = true;
      try {
        const [all, attendance] = await Promise.all([api.sessions(), api.sessionAttendance(session.id)]);
        if (!active) return;
        const current = all.find((item) => item.id === session.id);
        if (current) {
          if (session.status === "running" && current.status !== "running") {
            const finalized = await api.sessionAttendance(session.id);
            if (!active) return;
            setRecords(finalized.records); closeCamera();
          } else setRecords(attendance.records);
          setSession(current);
        }
      } catch (err) { if (active) setError(err.message); }
      finally { pending = false; }
    };
    load();
    const timer = session.status === "running" ? setInterval(load, 3000) : null;
    return () => { active = false; if (timer) clearInterval(timer); };
  }, [session?.id, session?.status]);

  useEffect(() => {
    if (session?.source !== "cctv" || !session?.worker_running) { setCctvFrame(""); return; }
    let active = true; let pending = false; let url;
    const load = async () => {
      if (pending) return;
      pending = true;
      try {
        const frame = await api.sessionFrame(session.id);
        if (!active) return;
        const next = URL.createObjectURL(frame); setCctvFrame(next);
        if (url) URL.revokeObjectURL(url); url = next;
      } catch { /* A newly started CCTV stream may not have a preview yet. */ }
      finally { pending = false; }
    };
    load(); const timer = setInterval(load, 700);
    return () => { active = false; clearInterval(timer); if (url) URL.revokeObjectURL(url); };
  }, [session?.id, session?.source, session?.worker_running]);

  const drawLiveOverlay = (faces, origW, origH) => {
    const video = videoRef.current;
    const canvas = overlayCanvasRef.current;
    if (!video || !canvas) return;
    const rect = video.getBoundingClientRect();
    if (canvas.width !== Math.round(rect.width) || canvas.height !== Math.round(rect.height)) {
      canvas.width = Math.round(rect.width);
      canvas.height = Math.round(rect.height);
    }
    const ctx = canvas.getContext("2d");
    ctx.clearRect(0, 0, canvas.width, canvas.height);
    if (!faces || !faces.length) return;
    const scaleX = canvas.width / origW;
    const scaleY = canvas.height / origH;

    faces.forEach((face) => {
      const [x1, y1, x2, y2] = face.bbox;
      // Mirror horizontally because video has scaleX(-1)
      const bx = (origW - x2) * scaleX;
      const by = y1 * scaleY;
      const bw = (x2 - x1) * scaleX;
      const bh = (y2 - y1) * scaleY;
      const isRec = face.recognized;

      ctx.lineWidth = 2.5;
      ctx.strokeStyle = isRec ? "#10b981" : "#f59e0b";
      ctx.strokeRect(bx, by, bw, bh);

      const label = isRec ? `${face.name || "Student"} (${face.roll_no || ""})` : "Face Detected";
      ctx.font = "bold 11px system-ui, sans-serif";
      const tw = ctx.measureText(label).width;
      const pillW = tw + 12;
      const pillH = 19;
      const pillY = Math.max(3, by - pillH - 3);

      ctx.fillStyle = isRec ? "rgba(16, 185, 129, 0.95)" : "rgba(245, 158, 11, 0.95)";
      if (ctx.roundRect) {
        ctx.beginPath();
        ctx.roundRect(bx, pillY, pillW, pillH, 4);
        ctx.fill();
      } else {
        ctx.fillRect(bx, pillY, pillW, pillH);
      }

      ctx.fillStyle = "#ffffff";
      ctx.fillText(label, bx + 6, pillY + 13);
    });
  };

  useEffect(() => {
    if (!cameraActive || session?.source !== "device" || session?.status !== "running") return;
    let cancelled = false; let timer;
    if (!captureCanvasRef.current && typeof document !== "undefined") {
      captureCanvasRef.current = document.createElement("canvas");
    }
    const scan = async () => {
      try {
        if (endingRef.current || Date.now() >= deadlineRef.current) return;
        const video = videoRef.current;
        if (!video || video.readyState < 2 || !video.videoWidth) return;
        const canvas = captureCanvasRef.current || document.createElement("canvas");
        const targetWidth = Math.min(video.videoWidth, 640);
        canvas.width = targetWidth;
        canvas.height = Math.round(video.videoHeight * targetWidth / video.videoWidth);
        const ctx = canvas.getContext("2d", { willReadFrequently: false });
        ctx.drawImage(video, 0, 0, canvas.width, canvas.height);
        const blob = await new Promise((resolve) => canvas.toBlob(resolve, "image/jpeg", 0.70));
        if (cancelled || !blob) return;
        const result = await api.uploadLectureFrame(session.id, blob);
        if (cancelled) return;
        setError("");
        if (Array.isArray(result?.detected_faces)) {
          setLiveFaces(result.detected_faces);
          drawLiveOverlay(result.detected_faces, canvas.width, canvas.height);
        }
        if (result.status !== "running") {
          setSession((current) => ({ ...current, status: result.status })); closeCamera();
        }
      } catch (err) {
        if (!cancelled && Date.now() < deadlineRef.current && !endingRef.current) setError("Camera upload interrupted: " + err.message);
      } finally {
        if (!cancelled && !endingRef.current && Date.now() < deadlineRef.current) timer = setTimeout(scan, 90);
      }
    };
    scan();
    return () => { cancelled = true; clearTimeout(timer); };
  }, [cameraActive, session?.id, session?.source, session?.status]);

  const refreshDevices = async () => {
    setError(""); let permission;
    try {
      permission = await navigator.mediaDevices.getUserMedia({ video: true, audio: false });
      const found = (await navigator.mediaDevices.enumerateDevices()).filter((item) => item.kind === "videoinput");
      setDevices(found);
      if (!found.some((item) => item.deviceId === deviceId)) setDeviceId(found.find((item) => !/phone link|mobile|connected camera/i.test(item.label))?.deviceId || found[0]?.deviceId || "");
    } catch (err) { setError(err.message || "Camera access is unavailable. Use localhost or HTTPS and allow camera permission."); }
    finally { permission?.getTracks().forEach((track) => track.stop()); }
  };
  const startLecture = async () => {
    if (!section || !section.student_ids.length) { setError("Choose a course with enrolled students first."); return; }
    if (mode === "device" && (!Number.isInteger(Number(duration)) || Number(duration) < 1 || Number(duration) > 480)) { setError("Set a lecture duration between 1 and 480 minutes."); return; }
    setBusy(true); setError(""); endingRef.current = false;
    try {
      if (mode === "device") {
        if (!navigator.mediaDevices?.getUserMedia) throw new Error("Camera access requires localhost or HTTPS and a supported browser.");
        const stream = await navigator.mediaDevices.getUserMedia({ video: deviceId ? { deviceId: { exact: deviceId }, width: { ideal: 1280 }, height: { ideal: 720 } } : { facingMode: "user", width: { ideal: 1280 }, height: { ideal: 720 } }, audio: false });
        streamRef.current = stream;
        stream.getVideoTracks()[0].addEventListener("ended", () => { closeCamera(); setError("The camera disconnected. Resume promptly to preserve capture continuity."); }, { once: true });
        videoRef.current.srcObject = stream; await videoRef.current.play();
        if (videoRef.current.readyState < 2) await new Promise((resolve, reject) => {
          const video = videoRef.current;
          const finish = () => { clearTimeout(timeout); video.removeEventListener("loadeddata", finish); resolve(); };
          const timeout = setTimeout(() => { video.removeEventListener("loadeddata", finish); reject(new Error("The camera did not deliver a frame. Check the selected device and try again.")); }, 10000);
          video.addEventListener("loadeddata", finish, { once: true });
          if (video.readyState >= 2) finish();
        });
        const lecture = running && session.source === "device" ? session : await api.startDeviceLecture(classroomId, sectionId, duration);
        setSession(lecture); setCameraActive(true); setRecords([]);
        onResult({ ok: true, message: "Lecture camera started. Multi-face detection is active." });
      } else {
        if (!cameraId) throw new Error("Select a registered CCTV camera.");
        setSession(await api.startSession(classroomId, "", section.student_ids, sectionId, cameraId)); setRecords([]);
        onResult({ ok: true, message: "CCTV lecture started with automatic attendance." });
      }
    } catch (err) { closeCamera(); setError(err.message); }
    finally { setBusy(false); }
  };
  const endLecture = async () => {
    if (!session || endingRef.current) return;
    endingRef.current = true; setBusy(true); setError("");
    try {
      const ended = await api.stopSession(session.id); setSession(ended); closeCamera();
      const attendance = await api.sessionAttendance(session.id); setRecords(attendance.records);
      onResult({ ok: ended.status === "completed", message: ended.status === "completed" ? "Lecture completed. Attendance is finalized; review only missed students." : "Capture was incomplete. Recognized students are preserved; automatic absences were not assigned." });
    } catch (err) { setError(err.message); }
    finally { endingRef.current = false; setBusy(false); }
  };
  const switchMode = (value) => { closeCamera(); setMode(value); setError(""); };

  const handlePhotoSelect = (e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setPhotoFile(file);
    setPhotoResults(null);
    setError("");
    const url = URL.createObjectURL(file);
    setPhotoPreview(url);
  };

  const drawPhotoBoxes = (results, imgEl) => {
    const canvas = photoCanvasRef.current;
    if (!imgEl || !canvas) return;
    const cw = imgEl.clientWidth || 600;
    const ch = imgEl.clientHeight || 400;
    canvas.width = cw;
    canvas.height = ch;
    const ctx = canvas.getContext("2d");
    ctx.clearRect(0, 0, cw, ch);
    const nw = imgEl.naturalWidth || cw;
    const nh = imgEl.naturalHeight || ch;
    const scaleX = cw / nw;
    const scaleY = ch / nh;

    results.forEach((r) => {
      if (!r.bbox) return;
      const [x1, y1, x2, y2] = r.bbox;
      const bx = x1 * scaleX;
      const by = y1 * scaleY;
      const bw = (x2 - x1) * scaleX;
      const bh = (y2 - y1) * scaleY;
      const isRec = r.recognized;

      ctx.lineWidth = 3;
      ctx.strokeStyle = isRec ? "#10b981" : "#f59e0b";
      ctx.strokeRect(bx, by, bw, bh);

      const label = isRec ? `${r.name || "Student"} (${r.roll_no || ""})` : "Face Detected";
      const fontSize = Math.max(12, Math.round(cw / 50));
      ctx.font = `bold ${fontSize}px system-ui, sans-serif`;
      const tw = ctx.measureText(label).width;
      const pillW = tw + 14;
      const pillH = fontSize + 10;
      const pillY = Math.max(2, by - pillH - 2);

      ctx.fillStyle = isRec ? "rgba(16, 185, 129, 0.95)" : "rgba(245, 158, 11, 0.95)";
      if (ctx.roundRect) {
        ctx.beginPath();
        ctx.roundRect(bx, pillY, pillW, pillH, 4);
        ctx.fill();
      } else {
        ctx.fillRect(bx, pillY, pillW, pillH);
      }
      ctx.fillStyle = "#ffffff";
      ctx.fillText(label, bx + 7, pillY + fontSize);
    });
  };

  const scanPhoto = async () => {
    if (!photoFile) { setError("Please choose a photo to scan."); return; }
    setPhotoScanning(true); setError("");
    try {
      const res = await api.recognize(photoFile, classroomId, sectionId);
      setPhotoResults(res);
      const img = document.getElementById("photo-preview-image");
      if (img && Array.isArray(res?.results)) {
        drawPhotoBoxes(res.results, img);
      }
      if (res.recognized_count > 0) {
        onResult({ ok: true, message: `Multi-face scan: ${res.detected_count} face(s) detected, ${res.recognized_count} marked present!` });
      } else if (res.detected_count > 0) {
        onResult({ ok: true, message: `Multi-face scan: ${res.detected_count} face(s) detected. None in registered gallery.` });
      } else {
        setError(res.message || "No faces found in photo.");
      }
    } catch (err) {
      setError(err.message || "Photo recognition failed.");
    } finally {
      setPhotoScanning(false);
    }
  };

  return <section className="attendance-layout"><div className="camera-panel panel">
    <div className="camera-header"><div><span className="eyebrow">LECTURE ATTENDANCE</span><h3>Automatic attendance station</h3></div><span className={"live-indicator " + (cameraActive || session?.worker_running ? "on" : "")}><i />{running ? "Lecture running" : "Lecture idle"}</span></div>
    <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 8, marginTop: 4 }}>
      <span style={{ fontSize: "12px", color: "var(--muted)" }}>
        Select college classroom & course offering directly below:
      </span>
      <button
        type="button"
        className="secondary-button"
        style={{ fontSize: "11px", padding: "4px 8px" }}
        onClick={() => setShowMatrix(!showMatrix)}
      >
        {showMatrix ? "Hide Timetable Matrix" : "🏫 View Classroom Timetable Matrix"}
      </button>
    </div>

    {showMatrix && (
      <div className="timetable-matrix-panel" style={{
        background: "var(--surface)",
        border: "1px solid var(--border)",
        borderRadius: "8px",
        padding: "14px",
        marginBottom: "14px",
        maxHeight: "340px",
        overflowY: "auto",
        boxShadow: "0 4px 12px rgba(0,0,0,0.06)"
      }}>
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 8 }}>
          <strong style={{ fontSize: "13px" }}>🏛️ College Classroom & Timetable Matrix (GHRCEM Sem-VII)</strong>
          <span style={{ fontSize: "11px", color: "var(--muted)" }}>Click any offering to select</span>
        </div>
        <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fill, minmax(280px, 1fr))", gap: "8px" }}>
          {activeClassrooms.map((c) => {
            const cSections = sections.filter(s => String(s.classroom_id) === String(c.id));
            const isSelected = String(c.id) === String(classroomId);
            return (
              <div
                key={c.id}
                style={{
                  border: isSelected ? "2px solid #2563eb" : "1px solid var(--border)",
                  borderRadius: "6px",
                  padding: "8px 10px",
                  background: isSelected ? "rgba(37, 99, 235, 0.05)" : "var(--background)",
                  fontSize: "12px"
                }}
              >
                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 4 }}>
                  <strong>Room {c.room_number}</strong>
                  <span className="count-badge" style={{ fontSize: "10px", background: c.room_type?.includes("Lab") ? "#8b5cf6" : "#2563eb", color: "#fff" }}>
                    {c.category || c.classification || "Classroom"}
                  </span>
                </div>
                <div style={{ color: "var(--muted)", fontSize: "11px", marginBottom: 6 }}>
                  {c.floor || "College Campus"} · {c.classification}
                </div>
                {cSections.length > 0 ? (
                  <div style={{ display: "flex", flexDirection: "column", gap: 3 }}>
                    {cSections.map(s => (
                      <button
                        key={s.id}
                        type="button"
                        style={{
                          textAlign: "left",
                          padding: "3px 6px",
                          borderRadius: "4px",
                          background: String(s.id) === String(sectionId) ? "#2563eb" : "rgba(0,0,0,0.03)",
                          color: String(s.id) === String(sectionId) ? "#fff" : "inherit",
                          border: "1px solid rgba(0,0,0,0.06)",
                          fontSize: "11px",
                          cursor: "pointer",
                        }}
                        onClick={() => {
                          setClassroomId(String(c.id));
                          chooseSection(String(s.id));
                          setShowMatrix(false);
                        }}
                      >
                        ▸ {s.course} {s.teacher_code ? `(${s.teacher_code})` : ""} — {s.teacher_name || s.teacher_username}
                      </button>
                    ))}
                  </div>
                ) : (
                  <button
                    type="button"
                    style={{ fontSize: "11px", padding: "2px 6px", cursor: "pointer" }}
                    onClick={() => { setClassroomId(String(c.id)); setShowMatrix(false); }}
                  >
                    Select Room {c.room_number}
                  </button>
                )}
              </div>
            );
          })}
        </div>
      </div>
    )}

    <Field
      label="Classroom"
      value={classroomId}
      disabled={busy || running}
      onChange={chooseClassroom}
      required
    >
      <option value="">Choose classroom ({activeClassrooms.length} available)</option>
      {activeClassrooms.map((item) => (
        <option key={item.id} value={item.id}>
          {item.display_label || `Room ${item.room_number} — ${item.classification || ""}`}
        </option>
      ))}
    </Field>

    <Field
      label="Course section"
      value={sectionId}
      disabled={busy || running}
      onChange={chooseSection}
      required
    >
      <option value="">Choose course</option>
      {classroomId ? (
        <>
          <optgroup label={`Scheduled Lectures in Room ${room?.room_number || ""}`}>
            {sections
              .filter((item) => String(item.classroom_id) === String(classroomId))
              .map((item) => (
                <option key={item.id} value={item.id}>
                  {item.display_label || `${item.course} · ${item.section} · ${item.start_time}–${item.end_time}`}
                </option>
              ))}
          </optgroup>
          <optgroup label="All Other College Timetable Offerings">
            {sections
              .filter((item) => String(item.classroom_id) !== String(classroomId))
              .map((item) => (
                <option key={item.id} value={item.id}>
                  {item.display_label || `${item.course} · ${item.section} · ${item.start_time}–${item.end_time}`}
                </option>
              ))}
          </optgroup>
        </>
      ) : (
        sections.map((item) => (
          <option key={item.id} value={item.id}>
            {item.display_label || `${item.course} · ${item.section} · ${item.start_time}–${item.end_time}`}
          </option>
        ))
      )}
    </Field>

    {room && (
      <div style={{
        background: "rgba(37, 99, 235, 0.05)",
        border: "1px solid rgba(37, 99, 235, 0.2)",
        borderRadius: "8px",
        padding: "10px 14px",
        margin: "8px 0 12px 0",
        fontSize: "12px"
      }}>
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 4 }}>
          <strong style={{ color: "#1d4ed8" }}>
            🏛️ Room {room.room_number} — {room.classification || "Classroom"} ({room.floor || "Campus"})
          </strong>
          <span className="count-badge" style={{ background: room.room_type?.includes("Lab") ? "#8b5cf6" : "#2563eb", color: "#fff", fontSize: "10px" }}>
            {room.category || room.room_type || "Theory"}
          </span>
        </div>
        {room.lectures_summary && (
          <div style={{ color: "var(--muted)", fontSize: "11px", marginBottom: section ? 4 : 0 }}>
            {room.lectures_summary}
          </div>
        )}
        {section && (
          <div style={{ marginTop: 4, paddingTop: 4, borderTop: "1px dashed rgba(37, 99, 235, 0.2)", display: "flex", gap: 12, flexWrap: "wrap", color: "var(--strong)" }}>
            <span><strong>Faculty:</strong> {section.teacher_name || section.teacher_username} {section.teacher_code ? `(${section.teacher_code})` : ""}</span>
            <span><strong>Time:</strong> {section.start_time}–{section.end_time}</span>
            <span><strong>Roster:</strong> {section.student_ids.length} Enrolled</span>
          </div>
        )}
      </div>
    )}

    <p>{section?.student_ids.length || 0} enrolled students. Only this saved roster can receive attendance.</p>
    {!roomSections.length && <p>Set up a course and enroll students before starting a lecture. {onSetupCourses && <button type="button" className="secondary-button" onClick={onSetupCourses}>Open Courses &amp; Cameras</button>}</p>}
    <div className="attendance-mode-tabs">
      <button type="button" disabled={busy || running} className={mode === "device" ? "active" : ""} onClick={() => switchMode("device")}>Integrated / device camera</button>
      <button type="button" disabled={busy || running} className={mode === "photo" ? "active" : ""} onClick={() => switchMode("photo")}>📸 Multi-face photo upload</button>
      <button type="button" disabled={busy || running} className={mode === "cctv" ? "active" : ""} onClick={() => switchMode("cctv")}>CCTV camera</button>
    </div>
    {mode === "device" ? <>
      <div className="field-grid"><Field label="Camera source" value={deviceId} disabled={busy || running} onChange={setDeviceId}><option value="">Default device camera</option>{devices.map((item, index) => <option key={item.deviceId || index} value={item.deviceId}>{item.label || `Camera ${index + 1}`}</option>)}</Field><Field label="Lecture duration (minutes)" type="number" value={duration} disabled={busy || running} onChange={setDuration} required /></div>
      <button type="button" className="secondary-button" disabled={busy || running} onClick={refreshDevices}>Refresh camera list</button>
      <p>Press Start lecture once. Keep this page open; multi-face detection continuously identifies all students in frame.</p>
      <div className="device-camera-frame" style={{ position: "relative" }}>
        <video ref={videoRef} autoPlay playsInline muted />
        <canvas ref={overlayCanvasRef} style={{ position: "absolute", top: 0, left: 0, width: "100%", height: "100%", pointerEvents: "none" }} />
        <div className="device-camera-overlay">
          <span>{cameraActive ? "LIVE" : "CAMERA OFF"}</span>
          <small>{cameraActive ? (liveFaces.length > 0 ? `👥 ${liveFaces.length} face${liveFaces.length > 1 ? "s" : ""} detected` : "Multi-face scanner active…") : "Start or resume the lecture to open the camera"}</small>
        </div>
      </div>
      {cameraActive && liveFaces.length > 0 && (
        <div className="device-results" style={{ marginTop: 12 }}>
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 6 }}>
            <strong style={{ fontSize: 13, color: "var(--strong)" }}>Live Faces in View ({liveFaces.length})</strong>
            <span className="count-badge" style={{ background: "#22c55e", color: "#fff" }}>
              {liveFaces.filter(f => f.recognized).length} Recognized
            </span>
          </div>
          {liveFaces.map((face, idx) => (
            <div key={idx} className="device-result">
              <span className={"result-dot " + (face.recognized ? "recognized" : "unknown")} />
              <div>
                <strong>{face.recognized ? face.name : "Face Detected"}</strong>
                <small>{face.recognized ? `Roll: ${face.roll_no} · Confidence: ${(face.score * 100).toFixed(0)}%` : "Not enrolled in roster or unknown face"}</small>
              </div>
              <em>{face.recognized ? "✓ Present" : "Active"}</em>
            </div>
          ))}
        </div>
      )}
      {running && <p role="status">{remaining === null ? "Checking lecture timer…" : `${Math.floor(remaining / 60)}:${String(remaining % 60).padStart(2, "0")} remaining`} · {present.length} students present</p>}
    </> : mode === "photo" ? (
      <div className="photo-attendance-panel" style={{ marginTop: 12 }}>
        <p style={{ color: "var(--muted)", fontSize: 12, marginBottom: 12 }}>
          Upload a group photo or classroom picture to detect multiple faces and mark attendance for all recognized students simultaneously.
        </p>
        <div style={{ display: "flex", gap: 10, alignItems: "center", flexWrap: "wrap", marginBottom: 14 }}>
          <input type="file" accept="image/*" id="photo-upload-input" onChange={handlePhotoSelect} style={{ display: "none" }} />
          <label htmlFor="photo-upload-input" className="secondary-button" style={{ cursor: "pointer", display: "inline-block" }}>
            📁 Choose Classroom Photo
          </label>
          {photoFile && <span style={{ fontSize: 12, color: "var(--strong)" }}>{photoFile.name} ({(photoFile.size / 1024).toFixed(0)} KB)</span>}
          {photoFile && (
            <button type="button" className="primary-button" disabled={photoScanning} onClick={scanPhoto}>
              {photoScanning ? "Detecting Faces…" : "Detect & Mark Attendance"}
            </button>
          )}
        </div>

        {photoPreview && (
          <div style={{ position: "relative", maxWidth: 640, borderRadius: 10, overflow: "hidden", border: "1px solid var(--line)", background: "#0a0a0a", marginBottom: 14 }}>
            <img id="photo-preview-image" src={photoPreview} alt="Attendance photo" onLoad={() => { if (photoResults?.results) drawPhotoBoxes(photoResults.results, document.getElementById("photo-preview-image")); }} style={{ width: "100%", display: "block" }} />
            <canvas ref={photoCanvasRef} style={{ position: "absolute", top: 0, left: 0, width: "100%", height: "100%", pointerEvents: "none" }} />
          </div>
        )}

        {photoResults && (
          <div className="device-results" style={{ marginTop: 12 }}>
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 8 }}>
              <strong style={{ fontSize: 13, color: "var(--strong)" }}>
                Multi-Face Detection Results ({photoResults.detected_count || 0} Faces Detected)
              </strong>
              <span className="count-badge" style={{ background: "#22c55e", color: "#fff" }}>
                {photoResults.recognized_count || 0} Recognized
              </span>
            </div>
            {photoResults.results?.map((item, idx) => (
              <div key={idx} className="device-result">
                <span className={"result-dot " + (item.recognized ? "recognized" : "unknown")} />
                <div>
                  <strong>{item.recognized ? item.name : "Unrecognized / Unknown Face"}</strong>
                  <small>{item.recognized ? `Roll: ${item.roll_no} · ${item.message}` : item.message || "Face not registered"}</small>
                </div>
                <em>{item.recognized ? "✓ Present Marked" : "Unknown"}</em>
              </div>
            ))}
          </div>
        )}
      </div>
    ) : <><Field label="Registered CCTV camera" value={cameraId} disabled={busy || running} onChange={setCameraId}><option value="">Choose camera</option>{roomCameras.map((item) => <option key={item.id} value={item.id}>{item.name}</option>)}</Field><div className="camera-frame">{cctvFrame ? <img className="cctv-live-frame" src={cctvFrame} alt="Live CCTV preview" /> : <div className="camera-placeholder">Start a registered CCTV camera to preview the lecture.</div>}</div></>}
    {error && <p role="alert" className="inline-error">{error}</p>}
    <div className="camera-actions">{mode !== "photo" && (!running || (mode === "device" && !cameraActive)) && <button type="button" className="primary-button" disabled={busy || !section || !section.student_ids.length} onClick={startLecture}>{busy ? "Starting…" : running ? "Resume lecture camera" : "Start lecture"}</button>}{running && <button type="button" className="secondary-button" disabled={busy} onClick={endLecture}>{busy ? "Ending…" : "End lecture early"}</button>}<button type="button" className="secondary-button" disabled={busy || (running && session?.source === "device")} onClick={onReview}>Review absences</button></div>
    {session && !running && <p role="status">Lecture #{session.id}: {session.status}. {session.status === "completed" ? "Attendance is finalized automatically." : "Incomplete captures do not assign automatic absences."}</p>}
  </div><aside className="panel station-info"><span className="eyebrow">CURRENT LECTURE</span><h3>{room ? `Room ${room.room_number}` : "Choose a classroom"}</h3><p>{section ? `${section.course} · ${section.section}` : "Choose a saved course section"}</p><div className="quick-item"><b>{present.length}</b><span>students present in this lecture</span></div>{present.map((item) => <div className="quick-item" key={item.student_id}><b>✓</b><span><strong>{item.name}</strong> · {item.roll_no}</span></div>)}{session?.status === "completed" && <p>{records.filter((item) => item.status === "absent").length} absent · {records.filter((item) => item.status === "excused").length} excused</p>}</aside></section>;
}
function StudentsPage({ students, attendance, onChanged }) {
  const [selected, setSelected] = useState(null);
  const [analytics, setAnalytics] = useState(null);
  const [busy, setBusy] = useState(false);
  const selectedRecords = selected ? attendance.filter((record) => record.student_id === selected.id) : [];
  const openStudent = async (student) => {
    setSelected(student); setAnalytics(null); setBusy(true);
    try { setAnalytics(await api.studentAnalytics(student.id)); }
    catch (error) { setAnalytics({ error: error.message }); }
    finally { setBusy(false); }
  };
  const deleteStudent = async (student) => {
    const confirmed = window.confirm("Delete " + student.name + " (" + student.roll_no + ")? This removes the student's face samples and attendance records and cannot be undone.");
    if (!confirmed) return;
    setBusy(true);
    try {
      await api.deleteStudent(student.id);
      setSelected(null);
      setAnalytics(null);
      await onChanged();
    } catch (error) {
      window.alert(error.message);
    } finally {
      setBusy(false);
    }
  };
  return <section className="panel"><div className="panel-heading"><div><span className="eyebrow">CAMPUS DIRECTORY</span><h3>Registered students</h3></div><span className="count-badge">{students.length}</span></div>
    {students.length === 0 ? <EmptyState text="No students registered yet." /> : <div className="table-wrap"><table><thead><tr><th>Student</th><th>Roll number</th><th>Department</th><th>Year</th><th>Registered</th><th /></tr></thead><tbody>{students.map((student) => <tr key={student.id}><td><div className="student-cell"><div className="avatar">{student.name.charAt(0).toUpperCase()}</div><strong>{student.name}</strong></div></td><td>{student.roll_no}</td><td>{student.department}</td><td>{student.year}</td><td>{new Date(student.created_at).toLocaleDateString()}</td><td><div className="table-actions"><button className="text-button" onClick={() => openStudent(student)}>View details</button><button className="text-button danger-text" onClick={() => deleteStudent(student)} disabled={busy}>Delete</button></div></td></tr>)}</tbody></table></div>}
    {selected && (
      <StudentDetailModal
        studentId={selected.id}
        studentName={selected.name}
        onClose={() => setSelected(null)}
      />
    )}</section>;
}
function ReportsPage({ attendance, students, loading }) {
  const [date, setDate] = useState(""); const [rollNo, setRollNo] = useState("");
  const filtered = attendance.filter((record) => (!date || record.attendance_date === date) && (!rollNo || record.roll_no.toLowerCase().includes(rollNo.trim().toLowerCase())));
  const presentStudents = new Set(filtered.filter((record) => record.status === "present").map((record) => record.student_id)); const graded = filtered.filter((record) => record.reviewed && ["present", "late", "absent"].includes(record.status)); const rate = graded.length ? Math.round(100 * graded.filter((record) => ["present", "late"].includes(record.status)).length / graded.length) : 0;
  const exportCsv = () => { const header = ["Date", "Roll Number", "Name", "Status", "Marked At"]; const rows = filtered.map((record) => [record.attendance_date, record.roll_no, record.name, record.status, record.marked_at]); const csv = [header, ...rows].map((row) => row.map((value) => `"${String(value ?? "").replaceAll('"', '""')}"`).join(",")).join("\n"); const blob = new Blob([csv], { type: "text/csv;charset=utf-8;" }); const url = URL.createObjectURL(blob); const link = document.createElement("a"); link.href = url; link.download = `campuseye-attendance-${date || "all"}.csv`; link.click(); URL.revokeObjectURL(url); };
  return <section><div className="panel report-toolbar"><div><span className="eyebrow">ATTENDANCE REPORTS</span><h3>Search and review records</h3><p>Filter attendance by date or roll number, then export the current result set.</p></div><div className="report-filters"><label className="field"><span>Date</span><input type="date" value={date} onChange={(e) => setDate(e.target.value)} /></label><label className="field"><span>Roll number</span><input value={rollNo} onChange={(e) => setRollNo(e.target.value)} placeholder="Search roll number" /></label><button className="secondary-button" onClick={() => { setDate(""); setRollNo(""); }}>Clear</button><button className="primary-button" onClick={exportCsv} disabled={!filtered.length}>Export CSV</button></div></div><section className="stat-grid"><StatCard label="Matching Records" value={loading ? "—" : filtered.length} icon="▤" /><StatCard label="Students Present" value={loading ? "—" : presentStudents.size} icon="✓" /><StatCard label="Finalized Lecture Rate" value={loading ? "—" : `${rate}%`} icon="↗" /><StatCard label="Registered Students" value={loading ? "—" : students.length} icon="◌" /></section><div className="panel"><div className="panel-heading"><div><span className="eyebrow">RESULTS</span><h3>Attendance records</h3></div><span className="count-badge">{filtered.length}</span></div>{filtered.length === 0 ? <EmptyState text="No attendance records match these filters." /> : <div className="table-wrap"><table><thead><tr><th>Date</th><th>Student</th><th>Roll number</th><th>Status</th><th>Marked at</th></tr></thead><tbody>{filtered.map((record) => <tr key={record.id}><td>{record.attendance_date}</td><td>{record.name}</td><td>{record.roll_no}</td><td><span className="present-badge">{record.status}</span></td><td>{new Date(record.marked_at).toLocaleString()}</td></tr>)}</tbody></table></div>}</div></section>;
}

function AdminPage({ onDataChanged }) {
  const [token, setToken] = useState(""); const [verified, setVerified] = useState(false); const [busy, setBusy] = useState(false); const [message, setMessage] = useState(null);
  const verify = async () => { setBusy(true); setMessage(null); try { await api.verifyAdmin(); setVerified(true); setMessage({ type: "success", text: "Admin token verified. Protected actions are unlocked." }); } catch (error) { setVerified(false); setMessage({ type: "error", text: error.message }); } finally { setBusy(false); } };
  const clearData = async () => { if (!verified) return; if (!window.confirm("Delete every registered student, face embedding, and attendance record? This cannot be undone.")) return; setBusy(true); setMessage(null); try { const result = await api.clearStudents(); setMessage({ type: "success", text: result.message }); onDataChanged(); } catch (error) { setMessage({ type: "error", text: error.message }); } finally { setBusy(false); } };
  return <section className="form-layout"><div className="panel form-panel"><div className="panel-heading"><div><span className="eyebrow">ADMINISTRATION</span><h3>Protected system controls</h3></div></div><p className="admin-copy">Verify your signed-in administrator account to unlock protected controls.</p><div className="camera-actions"><button className="primary-button" onClick={verify} disabled={busy}>{busy ? "Checking…" : "Verify admin access"}</button>{verified && <span className="mini-status"><i /> Admin verified</span>}</div>{message && <div className={`inline-error ${message.type === "success" ? "inline-success" : ""}`}>{message.text}</div>}</div><div className="panel tips-panel"><span className="eyebrow">DATA MANAGEMENT</span><h3>Clear student data</h3><p className="admin-copy">Remove registered students and their attendance records from the current database.</p><button className="secondary-button danger-button" onClick={clearData} disabled={!verified || busy}>Delete All Student Data</button></div></section>;
}

/** Signup creates database credentials; privileged teacher access waits for review. */
function LoginPage({ onLogin }) {
  const [registering, setRegistering] = useState(false);
  const [role, setRole] = useState("student");
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [adminToken, setAdminToken] = useState("");
  const [enrollmentStep, setEnrollmentStep] = useState(false);
  const [busy, setBusy] = useState(false);
  const [waking, setWaking] = useState(false);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");
  useEffect(() => {
    let active = true;
    const timer = setTimeout(() => { if (active) setWaking(true); }, 1200);
    wakeBackend().finally(() => {
      clearTimeout(timer);
      if (active) setWaking(false);
    });
    return () => { active = false; clearTimeout(timer); };
  }, []);
  const switchMode = () => { setRegistering(!registering); setError(""); setMessage(""); setPassword(""); setConfirmPassword(""); setAdminToken(""); };
  const submit = async (event) => {
    event.preventDefault(); setError(""); setMessage("");
    if (registering && password !== confirmPassword) { setError("Passwords must match."); return; }
    const normalizedUsername = username.trim();
    if (registering && !/^[A-Za-z0-9_.@-]+$/.test(normalizedUsername)) {
      setError("Username must contain only letters, numbers, dots, underscores, @ or hyphens.");
      return;
    }
    setUsername(normalizedUsername);
    if (registering && role === "student") { setEnrollmentStep(true); return; }
    setBusy(true);
    try {
      if (registering) {
        const result = await api.registerAccount({ username: normalizedUsername, password, role, ...(role === "admin" ? { admin_token: adminToken } : {}) });
        setRegistering(false); setPassword(""); setConfirmPassword(""); setAdminToken(""); setMessage(result.message);
      } else {
        const result = await api.login(normalizedUsername, password, role);
        sessionStorage.setItem("campuseye_access_token", result.access_token);
        sessionStorage.setItem("campuseye_username", result.username || username);
        onLogin();
      }
    } catch (err) { setError(err.message); }
    finally { setBusy(false); }
  };
  if (enrollmentStep) return <main className="student-signup">
    <header className="role-header"><div><span className="eyebrow">CAMPUSEYE · STUDENT SIGNUP</span><h1>Complete your student registration</h1><p>Account: {username}. Add your profile and 3–8 face photos. Your account is created after all photos pass validation.</p><p>If your roll number already has a profile, ask an administrator to link your login.</p></div><button type="button" className="secondary-button" disabled={busy} onClick={() => { setEnrollmentStep(false); setError(""); }}>Back to credentials</button></header>
    {error && <div role="alert" className="inline-error">{error}</div>}
    <RegisterPage account={{ username, password }} onBusyChange={(value) => { setBusy(value); if (value) setError(""); }} onError={setError} onRegistered={(text) => { setEnrollmentStep(false); setRegistering(false); setPassword(""); setConfirmPassword(""); setMessage(text); }} />
  </main>;
  return <div className="login-shell" style={{ position: "relative" }}>
    <div style={{ position: "absolute", top: 20, right: 24, zIndex: 10 }}>
      <ThemeSwitcher />
    </div>
    <div className="panel login-card"><div className="brand-mark">CE</div><span className="eyebrow">CAMPUSEYE</span><h1>{registering ? "Create your account" : "Welcome back"}</h1>
    <p>{registering ? "Students can sign in immediately. Teacher registrations require administrator approval." : "Choose your role to access your workspace."}</p>
    <form onSubmit={submit}>
      <Field label={registering ? "Register as" : "Sign in as"} value={role} onChange={(value) => { setRole(value); setAdminToken(""); setError(""); }} disabled={busy} required><option value="student">Student</option><option value="teacher">Teacher</option><option value="admin">Admin</option></Field>
      <label className="field"><span>Username</span><input value={username} onChange={(e) => setUsername(e.target.value)} maxLength={100} autoComplete="username" disabled={busy} required /></label>
      <label className="field"><span>Password</span><input type="password" value={password} onChange={(e) => setPassword(e.target.value)} autoComplete={registering ? "new-password" : "current-password"} disabled={busy} required /></label>
      {registering && <label className="field"><span>Confirm password</span><input type="password" value={confirmPassword} onChange={(e) => setConfirmPassword(e.target.value)} autoComplete="new-password" disabled={busy} required /></label>}
      {registering && role === "admin" && <label className="field"><span>Administrator registration token</span><input type="password" value={adminToken} onChange={(e) => setAdminToken(e.target.value)} autoComplete="off" disabled={busy} required /></label>}
      {waking && !error && <div role="status" className="inline-error">Waking up CampusEye server (may take ~30–60s on first visit)…</div>}
      {error && <div role="alert" className="inline-error">{error}</div>}{message && <div role="status" className="inline-error inline-success">{message}</div>}
      <button className="primary-button" disabled={busy}>{busy ? "Please wait…" : registering ? (role === "student" ? "Continue to profile & photos" : "Create account") : "Sign in"}</button>
    </form><button type="button" className="secondary-button auth-mode-switch" disabled={busy} onClick={switchMode}>{registering ? "Already registered? Sign in" : "Create an account"}</button>
  </div></div>;
}

function EmptyState({ text }) { return <div className="empty-state"><span>○</span><p>{text}</p></div>; }

export default App;

function ClassroomsPage({ classrooms, onChanged }) {
  const [form, setForm] = useState({ room_number: "", lecture: "", start_time: "09:00", end_time: "10:00", camera_name: "" });
  const [busy, setBusy] = useState(false); const [error, setError] = useState("");
  const save = async (e) => { e.preventDefault(); setBusy(true); setError(""); try { await api.createClassroom(form); setForm({ room_number: "", lecture: "", start_time: "09:00", end_time: "10:00", camera_name: "" }); await onChanged(); } catch (err) { setError(err.message); } finally { setBusy(false); } };
  return <section className="content-grid"><div className="panel form-panel"><span className="eyebrow">CLASSROOM MANAGEMENT</span><h3>Add a classroom</h3><p>Create rooms yourself, assign the lecture and time, then select the physical camera from the attendance console.</p><form onSubmit={save}><Field label="Classroom number" value={form.room_number} onChange={(v) => setForm({ ...form, room_number: v })} placeholder="e.g. A-204" required /><Field label="Lecture" value={form.lecture} onChange={(v) => setForm({ ...form, lecture: v })} placeholder="e.g. Data Structures" required /><div className="field-grid"><Field label="Start" type="time" value={form.start_time} onChange={(v) => setForm({ ...form, start_time: v })} /><Field label="End" type="time" value={form.end_time} onChange={(v) => setForm({ ...form, end_time: v })} /></div><Field label="Saved camera label (optional)" value={form.camera_name} onChange={(v) => setForm({ ...form, camera_name: v })} placeholder="e.g. Logitech C920" />{error && <div className="inline-error">{error}</div>}<button className="primary-button" disabled={busy}>{busy ? "Creating…" : "Add Classroom"}</button></form></div><div className="panel"><span className="eyebrow">ROOM CONSOLE</span><h3>{classrooms.length} classroom{classrooms.length === 1 ? "" : "s"}</h3>{classrooms.length === 0 ? <EmptyState text="No classrooms configured yet." /> : classrooms.map((room) => <div className="quick-item" key={room.id}><b>Room {room.room_number}</b><span><strong>{room.lecture}</strong> · {room.start_time}–{room.end_time} · {room.present_today} present today</span></div>)}</div></section>;
}

/** Render private workspaces using server-resolved roles and scoped API responses. */
function RoleWorkspace({ role, username, onLogout }) {
  const [page, setPage] = useState("dashboard");
  const [data, setData] = useState(null);
  const [teacherAnalytics, setTeacherAnalytics] = useState(null);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState(null);

  useEffect(() => {
    let active = true;
    let pending = false;
    const load = async () => {
      if (pending) return;
      pending = true;
      try {
        if (role === "student") {
          const result = await api.portal();
          if (active) { setData(result); setError(""); }
        } else {
          const [classrooms, sections, sessions, tAnalytics] = await Promise.all([
            api.classrooms(),
            api.sections(),
            api.sessions(),
            api.teacherAnalytics(username).catch(() => null),
          ]);
          if (active) {
            setData([classrooms, sections, sessions]);
            setTeacherAnalytics(tAnalytics);
            setError("");
          }
        }
      } catch (err) { if (active) setError(err.message); }
      finally { pending = false; }
    };
    load();
    const timer = setInterval(load, 15000);
    return () => { active = false; clearInterval(timer); };
  }, [role, username]);

  const signOut = () => {
    sessionStorage.removeItem("campuseye_access_token");
    sessionStorage.removeItem("campuseye_username");
    onLogout();
  };

  if (role === "student") {
    if (!data && !error) return <p role="status">Loading student portal…</p>;
    if (error) return <div className="inline-error">{error}</div>;
    return <StudentWorkspace data={data} username={username} onLogout={signOut} />;
  }

  return (
    <main className="main-content role-workspace">
      <header className="role-header">
        <div>
          <span className="eyebrow">CAMPUSEYE · TEACHER DASHBOARD</span>
          <h1>Faculty Attendance Station</h1>
          <p>Welcome, Professor {username}</p>
        </div>
        <div style={{ display: "flex", gap: "10px", alignItems: "center" }}>
          <ThemeSwitcher />
          <button className="secondary-button" onClick={signOut}>Sign out</button>
        </div>
      </header>

      <nav className="attendance-mode-tabs" aria-label="Teacher workspace" style={{ marginBottom: 20 }}>
        {[
          ["dashboard", "Overview & Class Analytics"],
          ["courses", "My Courses"],
          ["attendance", "Mark Attendance"],
          ["review", "Review Attendance"],
          ["timetable", "College Timetable"],
        ].map(([key, label]) => (
          <button
            key={key}
            type="button"
            className={page === key ? "active" : ""}
            onClick={() => { setPage(key); setNotice(null); }}
          >
            {label}
          </button>
        ))}
      </nav>

      {error && <p role="alert" className="inline-error">{error}</p>}
      {notice && <p role="status" className={"inline-error " + (notice.ok ? "inline-success" : "")}>{notice.message}</p>}
      {!data && !error && <p role="status">Loading teacher workspace…</p>}

      {data && page === "dashboard" && (
        <TeacherAnalyticsDashboard teacherAnalytics={teacherAnalytics} username={username} />
      )}
      {data && page === "courses" && <TeacherCourses username={username} />}
      {data && page === "attendance" && <AttendancePage classrooms={data[0]} students={[]} onReview={() => setPage("review")} onResult={setNotice} />}
      {data && page === "review" && <TeacherReviewPage />}
      {data && page === "timetable" && <CollegeTimetablePage />}
    </main>
  );
}

/** Review only camera absences; recognized presence is applied automatically. */
function SessionReview() {
  const [sessions, setSessions] = useState([]);
  const [id, setId] = useState("");
  const [records, setRecords] = useState([]);
  const [history, setHistory] = useState([]);
  const [downloading, setDownloading] = useState(false);
  const selectionRef = useRef(id);
  selectionRef.current = id;
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState("");
  const reload = async (sessionId = id) => {
    const all = await api.sessions();
    setSessions(all);
    if (sessionId) {
      const [attendance, reviews] = await Promise.all([api.sessionAttendance(sessionId), api.reviews(sessionId)]);
      if (String(selectionRef.current) !== String(sessionId)) return;
      setRecords(attendance.records); setHistory(reviews);
    }
  };
  useEffect(() => {
    let active = true;
    const load = async () => { if (active) try { await reload(); } catch (err) { if (active) setError(err.message); } };
    load(); const timer = setInterval(load, 5000);
    return () => { active = false; clearInterval(timer); };
  }, [id]);
  const act = async (action, success) => {
    setBusy(true); setError(""); setMessage("");
    try { await action(); setMessage(success); await reload(); }
    catch (err) { setError(err.message); }
    finally { setBusy(false); }
  };
  const selected = sessions.find((item) => String(item.id) === String(id));
  const finalized = ["completed", "reviewed"].includes(selected?.status);
  const absences = records.filter((row) => row.status === "absent");
  const present = records.filter((row) => ["present", "late"].includes(row.status));
  return <section className="panel"><h2>Review camera absences</h2><p>Recognized students are marked present automatically. After the session ends, only correct students the camera missed or confirm excused absences. Leave genuinely absent students unchanged.</p>
    <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: "10px", marginBottom: 12 }}>
      <div>
        <p style={{ margin: 0, fontSize: "12px", color: "var(--muted)" }}>
          Download official attendance sheets in Microsoft Excel format (.xlsx) for grading & academic records.
        </p>
      </div>
      <button
        type="button"
        className="secondary-button"
        disabled={downloading || sessions.length === 0}
        onClick={async () => {
          setDownloading(true);
          try {
            await api.downloadAllSessionsExcel();
            setMessage("Master attendance Excel sheet (all lectures) downloaded successfully!");
          } catch (err) {
            setError(err.message);
          } finally {
            setDownloading(false);
          }
        }}
        style={{ display: "inline-flex", alignItems: "center", gap: "6px", fontSize: "12px" }}
      >
        <span>📁</span> {downloading ? "Exporting…" : "Download All Lectures Excel (.xlsx)"}
      </button>
    </div>

    <Field label="Lecture" value={id} disabled={busy} onChange={(value) => { setId(value); setRecords([]); setHistory([]); setError(""); setMessage(""); }}><option value="">Choose a session</option>{sessions.map((item) => <option key={item.id} value={item.id}>#{item.id} · {new Date(item.started_at).toLocaleString()} · {item.status}</option>)}</Field>

    {id && (
      <div style={{
        display: "flex",
        alignItems: "center",
        justifyContent: "space-between",
        flexWrap: "wrap",
        gap: "12px",
        padding: "12px 16px",
        background: "rgba(16, 185, 129, 0.08)",
        border: "1px solid rgba(16, 185, 129, 0.25)",
        borderRadius: "8px",
        margin: "10px 0 16px"
      }}>
        <div>
          <strong style={{ display: "block", fontSize: "13px", color: "var(--strong)" }}>
            📊 Lecture Session #{id} Attendance Sheet
          </strong>
          <small style={{ color: "var(--muted)" }}>
            Includes all present, absent, excused, and late students with timestamps & review notes.
          </small>
        </div>
        <button
          type="button"
          className="primary-button"
          disabled={downloading}
          onClick={async () => {
            setDownloading(true);
            try {
              await api.downloadSessionExcel(id);
              setMessage(`Lecture #${id} Excel attendance sheet downloaded!`);
            } catch (err) {
              setError(err.message);
            } finally {
              setDownloading(false);
            }
          }}
          style={{
            background: "#10b981",
            color: "#fff",
            display: "inline-flex",
            alignItems: "center",
            gap: "7px",
            fontSize: "12px",
            boxShadow: "0 4px 12px rgba(16, 185, 129, 0.28)"
          }}
        >
          <span>📥</span> {downloading ? "Exporting Excel…" : "Download Excel Attendance (.xlsx)"}
        </button>
      </div>
    )}
    {sessions.length === 0 && <p>No lecture sessions yet.</p>}
    {message && <div role="status" className="inline-error inline-success">{message}</div>}
    {error && <p role="alert" className="inline-error">{error}</p>}
    {selected?.status === "running" && <><p>{present.length} students recognized so far. Absences are assigned when the camera session is completed.</p><button type="button" className="secondary-button" disabled={busy} onClick={() => act(() => api.stopSession(id), "Session ended. A successful capture finalizes attendance automatically; review only missed detections.")}>End camera session</button></>}
    {selected?.status === "stopped" && <button type="button" className="secondary-button" disabled={busy} onClick={() => act(() => api.approve(id), "Previous session finalized. Only absent students need corrections.")}>Finalize previous stopped session</button>}
    {selected && ["failed", "incomplete"].includes(selected.status) && <p role="status">This capture was interrupted. It has not assigned automatic absences or entered attendance percentages. Start a replacement session for a complete capture.</p>}
    {finalized && <><p>{present.length} present · {absences.length} absent · {records.filter((row) => row.status === "excused").length} excused</p>
      {absences.length === 0 ? <EmptyState text="No absences to review." /> : absences.map((row) => <div className="panel" key={row.student_id}><h3>{row.roll_no} · {row.name}</h3><p>Absent. Leave unchanged if the student did not attend.</p><div className="camera-actions">
        <button type="button" className="secondary-button" disabled={busy} onClick={() => act(() => api.review(id, row.student_id, "present", ""), `${row.name} marked present.`)}>Mark present</button>
        <button type="button" className="secondary-button" disabled={busy} onClick={() => act(() => api.review(id, row.student_id, "excused", ""), `${row.name}'s absence confirmed excused.`)}>Confirm excused</button>
      </div></div>)}
    </>}
    {present.length > 0 && <details><summary>Present students ({present.length})</summary>{present.map((row) => <p key={row.student_id}>{row.roll_no} · {row.name}</p>)}</details>}
    {history.length > 0 && <details><summary>Correction history</summary>{history.map((row) => <p key={row.id}>{row.actor} · student {row.student_id} · {row.previous_status} → {row.status}: {row.reason}</p>)}</details>}
  </section>;
}

/** Admin setup persists rosters once and keeps camera credentials out of API responses. */
function AcademicPage({ students, classrooms }) {
  const emptySection = { course: "", section: "", teacher_username: "", classroom_id: "", weekdays: [0, 1, 2, 3, 4], start_time: "09:00", end_time: "10:00", student_ids: [] };
  const [section, setSection] = useState(emptySection);
  const [sectionId, setSectionId] = useState("");
  const [sections, setSections] = useState([]);
  const [cameras, setCameras] = useState([]);
  const [cameraId, setCameraId] = useState("");
  const [camera, setCamera] = useState({ name: "", classroom_id: "", rtsp_url: "", enabled: true });
  const [accounts, setAccounts] = useState([]);
  const [consentStudent, setConsentStudent] = useState("");
  const [account, setAccount] = useState({ username: "", password: "", role: "teacher", student_id: "" });
  const [message, setMessage] = useState("");
  const [feedback, setFeedback] = useState({});
  const [busy, setBusy] = useState(false);
  const reload = async () => { const [s, c, users] = await Promise.all([api.sections(), api.cameras(), api.accounts()]); setSections(s); setCameras(c); setAccounts(users); };
  useEffect(() => { reload().catch((err) => setMessage(err.message)); }, []);
  const save = async (event, action, key = "general", successText = "Saved successfully.") => {
    event.preventDefault(); setBusy(true); setMessage("");
    setFeedback((current) => ({ ...current, [key]: { type: "pending", text: "Saving…" } }));
    try {
      const saved = await action();
      if (key === "section" && saved?.id) setSectionId(String(saved.id));
      if (key === "camera" && saved?.id) setCameraId(String(saved.id));
      // Report the committed save separately from refreshing the visible list.
      setFeedback((current) => ({ ...current, [key]: { type: "success", text: successText } }));
      try { await reload(); } catch (err) { setMessage("The save succeeded, but the saved list could not refresh: " + err.message); }
    } catch (err) {
      setFeedback((current) => ({ ...current, [key]: { type: "error", text: "Not saved: " + err.message } }));
    } finally { setBusy(false); }
  };
  const confirmation = (key) => feedback[key] && <div role={feedback[key].type === "error" ? "alert" : "status"} aria-live="polite" className={"inline-error " + (feedback[key].type === "success" ? "inline-success" : "")}>{feedback[key].text}</div>;
  return <section className="panel"><h2>Courses, enrollment, cameras and accounts</h2><p>Each session is one lecture. Timetables describe expected weekly meeting times; starting a session remains a teacher action. Camera networks and privacy policy must be configured before deployment.</p><p role="status">{message}</p>{confirmation("general")}<TeacherApprovals accounts={accounts} onChanged={reload} />
    <form onSubmit={(event) => save(event, () => api.createAccount({ ...account, student_id: account.role === "student" ? Number(account.student_id) : null }).then(() => setAccount({ ...account, password: "" })))}><h3>Provision account</h3>
      <Field label="Username" value={account.username} onChange={(value) => setAccount({ ...account, username: value })} required />
      <Field label="Password" type="password" value={account.password} onChange={(value) => setAccount({ ...account, password: value })} required />
      <Field label="Role" value={account.role} onChange={(value) => setAccount({ ...account, role: value })}><option value="teacher">Teacher</option><option value="student">Student</option></Field>
      {account.role === "student" && <Field label="Student" value={account.student_id} onChange={(value) => setAccount({ ...account, student_id: value })} required><option value="">Choose student</option>{students.map((item) => <option key={item.id} value={item.id}>{item.roll_no} · {item.name}</option>)}</Field>}
      <button className="primary-button" disabled={busy}>Create account</button>
    </form>
    <details><summary>Manage access</summary>{accounts.map((user) => <p key={user.id}>{user.username} · {user.role} · {user.status} <button type="button" disabled={busy} onClick={(event) => { if (window.confirm(`Revoke access for ${user.username}?`)) save(event, () => api.deleteAccount(user.id)); }}>Revoke account</button></p>)}</details>
    <form onSubmit={(event) => save(event, () => api.consent(consentStudent, true))}><h3>Biometric consent</h3><p>Existing enrollment is excluded from recognition until documented consent is recorded. Withdrawal deletes face templates immediately; manual attendance remains available.</p>
      <Field label="Student" value={consentStudent} onChange={setConsentStudent} required><option value="">Choose student</option>{students.map((item) => <option key={item.id} value={item.id}>{item.roll_no} · {item.name}</option>)}</Field>
      <button className="primary-button" disabled={busy || !consentStudent}>Record documented consent</button>
      <button type="button" className="secondary-button" disabled={busy || !consentStudent} onClick={(event) => { if (window.confirm("Withdraw consent and delete biometric templates?")) save(event, () => api.consent(consentStudent, false)); }}>Withdraw consent and delete templates</button>
    </form>
    <form onSubmit={(event) => save(event, () => api.saveSection({ ...section, classroom_id: Number(section.classroom_id) }, sectionId), "section", `Course ${section.course} · ${section.section} and ${section.student_ids.length} enrollment(s) saved successfully.`)}><h3>Course section & roster</h3>
      <Field label="Edit offering" value={sectionId} onChange={(id) => { setSectionId(id); const item = sections.find((value) => String(value.id) === id); setSection(item ? { ...item, weekdays: item.weekdays.split(",").map(Number) } : emptySection); }}><option value="">New offering</option>{sections.map((item) => <option key={item.id} value={item.id}>{item.course} · {item.section}</option>)}</Field>
      {["course", "section", "teacher_username"].map((name) => <Field key={name} label={name.replaceAll("_", " ")} value={section[name]} onChange={(value) => setSection({ ...section, [name]: value })} required />)}
      <Field label="Classroom" value={section.classroom_id} onChange={(value) => setSection({ ...section, classroom_id: value })} required><option value="">Choose classroom</option>{classrooms.map((item) => <option key={item.id} value={item.id}>{item.room_number}</option>)}</Field>
      <Field label="Start" type="time" value={section.start_time} onChange={(value) => setSection({ ...section, start_time: value })} required /><Field label="End" type="time" value={section.end_time} onChange={(value) => setSection({ ...section, end_time: value })} required />
      <label className="field">Weekdays<select multiple value={section.weekdays.map(String)} onChange={(event) => setSection({ ...section, weekdays: Array.from(event.target.selectedOptions, (option) => Number(option.value)) })}>{["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"].map((day, index) => <option key={day} value={index}>{day}</option>)}</select></label>
      <label className="field">Enrolled students<select multiple size={7} value={section.student_ids.map(String)} onChange={(event) => setSection({ ...section, student_ids: Array.from(event.target.selectedOptions, (option) => Number(option.value)) })}>{students.map((item) => <option key={item.id} value={item.id}>{item.roll_no} · {item.name}</option>)}</select></label>
      <button className="primary-button" disabled={busy}>{busy ? "Saving…" : "Save offering and enrollment"}</button>
      {confirmation("section")}
    </form>
    <section className="panel"><h3>Saved course sections ({sections.length})</h3>
      {sections.length === 0 ? <p>No course sections saved yet.</p> : sections.map((item) => <div className="quick-item" key={item.id}>
        <div><strong>{item.course} · {item.section}</strong><p>Room {classrooms.find((room) => room.id === item.classroom_id)?.room_number || item.classroom_id} · {item.start_time}–{item.end_time} · {item.student_ids.length} students · {item.teacher_username}</p></div>
        <button type="button" className="secondary-button" onClick={() => { setSectionId(String(item.id)); setSection({ ...item, weekdays: item.weekdays.split(",").map(Number) }); }}>Edit course</button>
      </div>)}
    </section>
    <form onSubmit={(event) => save(event, () => api.saveCamera({ ...camera, classroom_id: Number(camera.classroom_id) }, cameraId).then((saved) => { setCamera({ ...camera, rtsp_url: "" }); return saved; }), "camera", `Camera ${camera.name} saved successfully.`)}><h3>Camera registry / credential rotation</h3>
      <Field label="Edit camera" value={cameraId} onChange={(id) => { setCameraId(id); const item = cameras.find((value) => String(value.id) === id); setCamera(item ? { ...item, rtsp_url: "" } : { name: "", classroom_id: "", rtsp_url: "", enabled: true }); }}><option value="">New camera</option>{cameras.map((item) => <option key={item.id} value={item.id}>{item.name}</option>)}</Field>
      <Field label="Camera name" value={camera.name} onChange={(value) => setCamera({ ...camera, name: value })} required />
      <Field label="Classroom" value={camera.classroom_id} onChange={(value) => setCamera({ ...camera, classroom_id: value })} required><option value="">Choose classroom</option>{classrooms.map((item) => <option key={item.id} value={item.id}>{item.room_number}</option>)}</Field>
      <Field label="RTSP URL (replace credentials to rotate)" type="password" value={camera.rtsp_url} onChange={(value) => setCamera({ ...camera, rtsp_url: value })} required />
      <label><input type="checkbox" checked={camera.enabled} onChange={(event) => setCamera({ ...camera, enabled: event.target.checked })} /> Enabled</label>
      <button className="primary-button" disabled={busy}>{busy ? "Saving…" : "Save camera"}</button>
      {confirmation("camera")}
    </form>
    <section className="panel"><h3>Saved cameras ({cameras.length})</h3>
      {cameras.length === 0 ? <p>No cameras saved yet.</p> : cameras.map((item) => <div className="quick-item" key={item.id}>
        <div><strong>{item.name}</strong><p>Room {classrooms.find((room) => room.id === item.classroom_id)?.room_number || item.classroom_id} · {item.enabled ? "Enabled" : "Disabled"}</p></div>
        <button type="button" className="secondary-button" onClick={() => { setCameraId(String(item.id)); setCamera({ ...item, rtsp_url: "" }); }}>Edit camera</button>
      </div>)}
    </section>
  </section>;
}

/** Keep daily demo corrections separate from finalized academic lecture sessions. */
function TeacherReviewPage({ onChanged }) {
  const [mode, setMode] = useState("cctv");
  return <section className="panel"><h2>Teacher Review</h2>
    <div className="attendance-mode-tabs"><button className={mode === "device" ? "active" : ""} onClick={() => setMode("device")}>Previous demo absences</button><button className={mode === "cctv" ? "active" : ""} onClick={() => setMode("cctv")}>Lecture absences</button></div>
    {mode === "device" ? <DeviceAttendanceReview onChanged={onChanged} /> : <SessionReview />}
  </section>;
}

/** Device-camera presence also needs no approval; only existing absences are editable. */
function DeviceAttendanceReview({ onChanged }) {
  const [records, setRecords] = useState([]);
  const [message, setMessage] = useState(null);
  const [busy, setBusy] = useState(false);
  const [loading, setLoading] = useState(true);
  const reload = async () => { setRecords(await api.deviceReviews()); };
  useEffect(() => { reload().catch((err) => setMessage({ type: "error", text: err.message })).finally(() => setLoading(false)); }, []);
  const review = async (row, status) => {
    setBusy(true); setMessage(null);
    try {
      await api.reviewDevice(row.id, status, "");
      setMessage({ type: "success", text: `${row.name}: ${status === "present" ? "marked present" : "absence confirmed excused"}.` });
      await reload(); onChanged?.();
    } catch (err) { setMessage({ type: "error", text: err.message }); }
    finally { setBusy(false); }
  };
  const absences = records.filter((row) => row.status === "absent");
  return <section><p>Recognized students are already present. Correct only missed students or confirm excused absences. Unchanged students remain absent. Device-camera demo records remain separate from lecture percentages.</p>
    {message && <div role="status" className={"inline-error " + (message.type === "success" ? "inline-success" : "")}>{message.text}</div>}
    {loading ? <p>Loading absences…</p> : absences.length === 0 ? <EmptyState text="No device-camera absences to review. For lecture attendance, open Lecture absences." /> : absences.map((row) => <div className="panel" key={row.id}>
      <h3>{row.name} · {row.roll_no}</h3><p>Room {row.room} · {row.date} · absent</p>
      <div className="camera-actions"><button type="button" className="secondary-button" disabled={busy} onClick={() => review(row, "present")}>Mark present</button><button type="button" className="secondary-button" disabled={busy} onClick={() => review(row, "excused")}>Confirm excused</button></div>
    </div>)}
  </section>;
}

/** Administrators review public teacher registrations without exposing passwords. */
function TeacherApprovals({ accounts, onChanged }) {
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState("");
  const pending = accounts.filter((account) => account.role === "teacher" && account.status === "pending");
  const decide = async (id, status) => {
    setBusy(true); setMessage("");
    try {
      await api.approveTeacher(id, status);
      setMessage(status === "active" ? "Teacher approved. They can now sign in." : "Teacher registration rejected.");
      await onChanged();
    } catch (error) { setMessage(error.message); }
    finally { setBusy(false); }
  };
  return <section className="panel"><h3>Teacher registration approvals ({pending.length})</h3>
    <p>Only approved teachers can sign in, create courses, enroll students, and manage attendance for their assignments.</p>
    {message && <p role="status">{message}</p>}
    {!pending.length ? <p>No teacher registrations are awaiting approval.</p> : pending.map((account) => <div className="quick-item" key={account.id}><strong>{account.username}</strong><div className="camera-actions"><button type="button" className="primary-button" disabled={busy} onClick={() => decide(account.id, "active")}>Approve teacher</button><button type="button" className="secondary-button" disabled={busy} onClick={() => decide(account.id, "rejected")}>Reject</button></div></div>)}
  </section>;
}

/** Approved teachers own their course changes; the API enforces that ownership. */
function TeacherCourses({ username }) {
  const empty = () => ({ course: "", section: "", teacher_username: username, classroom_id: "", weekdays: [0, 1, 2, 3, 4], start_time: "09:00", end_time: "10:00", student_ids: [] });
  const [form, setForm] = useState(empty);
  const [id, setId] = useState("");
  const [courses, setCourses] = useState([]);
  const [options, setOptions] = useState(null);
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  useEffect(() => {
    let active = true;
    Promise.all([api.sections(), api.teachingOptions()]).then(([saved, directory]) => { if (active) { setCourses(saved); setOptions(directory); } }).catch((err) => { if (active) setError(err.message); });
    return () => { active = false; };
  }, []);
  const refreshDirectory = async () => {
    setBusy(true); setError("");
    try {
      const [saved, directory] = await Promise.all([api.sections(), api.teachingOptions()]);
      setCourses(saved); setOptions(directory);
    } catch (err) { setError(err.message); }
    finally { setBusy(false); }
  };
  const save = async (event) => {
    event.preventDefault(); setBusy(true); setError(""); setMessage("");
    try {
      const result = await api.saveSection({ ...form, classroom_id: Number(form.classroom_id), teacher_username: username }, id);
      setId(String(result.id)); setMessage("Course saved and assigned to you. The administrator can view this assignment immediately.");
      try { setCourses(await api.sections()); } catch (err) { setError("Course saved, but the list could not refresh: " + err.message); }
    } catch (err) { setError(err.message); }
    finally { setBusy(false); }
  };
  const edit = (course) => {
    setId(String(course.id));
    setForm({ ...course, classroom_id: String(course.classroom_id), weekdays: String(course.weekdays).split(",").map(Number) });
    setError(""); setMessage("");
  };
  return <section className="panel"><h2>My courses & rosters</h2><p>Create a course to assign it to yourself. Changes take effect immediately. Administrators can view and reassign all courses.</p><button type="button" className="secondary-button" disabled={busy} onClick={refreshDirectory}>Refresh courses &amp; student list</button>
    {error && <p role="alert" className="inline-error">{error}</p>}{message && <p role="status" className="inline-error inline-success">{message}</p>}
    {!options ? <p role="status">{error ? "Course setup could not load. Reopen My courses to retry." : "Loading course setup…"}</p> : <form onSubmit={save}>
      <h3>{id ? "Edit course" : "Create course"}</h3>
      <div className="field-grid"><Field label="Course" value={form.course} onChange={(value) => setForm({ ...form, course: value })} disabled={busy} required /><Field label="Section" value={form.section} onChange={(value) => setForm({ ...form, section: value })} disabled={busy} required /></div>
      <Field label="Classroom" value={form.classroom_id} onChange={(value) => setForm({ ...form, classroom_id: value })} disabled={busy} required><option value="">Choose a classroom</option>{options.classrooms.map((room) => <option key={room.id} value={room.id}>Room {room.room_number}</option>)}</Field>
      {!options.classrooms.length && <p>Ask an administrator to add a classroom before creating a course.</p>}
      <div className="field-grid"><Field label="Start time" type="time" value={form.start_time} onChange={(value) => setForm({ ...form, start_time: value })} disabled={busy} required /><Field label="End time" type="time" value={form.end_time} onChange={(value) => setForm({ ...form, end_time: value })} disabled={busy} required /></div>
      <fieldset disabled={busy}><legend>Meeting days</legend><div className="camera-actions">{["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"].map((label, day) => <label key={day}><input type="checkbox" checked={form.weekdays.includes(day)} onChange={(event) => setForm({ ...form, weekdays: event.target.checked ? [...form.weekdays, day] : form.weekdays.filter((value) => value !== day) })} /> {label}</label>)}</div></fieldset>
      <label className="field camera-roster-field"><span>Enrolled students (select one or more)</span><select multiple size={7} required disabled={busy} value={form.student_ids.map(String)} onChange={(event) => setForm({ ...form, student_ids: Array.from(event.target.selectedOptions, (option) => Number(option.value)) })}>{options.students.map((student) => <option key={student.id} value={student.id}>{student.roll_no} · {student.name}</option>)}</select><small>Hold Ctrl or Command to select multiple students. Student profiles must exist before enrollment.</small></label>
      <div className="camera-actions"><button className="primary-button" disabled={busy || !form.weekdays.length}>{busy ? "Saving…" : "Save course"}</button><button type="button" className="secondary-button" disabled={busy} onClick={() => { setId(""); setForm(empty()); setMessage(""); setError(""); }}>New course</button></div>
    </form>}
    <h3>Assigned to {username} ({courses.length})</h3>
    {!courses.length ? <p>No courses assigned yet.</p> : courses.map((course) => <div className="quick-item" key={course.id}><div><strong>{course.course} · {course.section}</strong><p>{course.start_time}–{course.end_time} · {course.student_ids.length} enrolled students</p></div><button type="button" className="secondary-button" disabled={busy} onClick={() => edit(course)}>Edit course & roster</button></div>)}
  </section>;
}

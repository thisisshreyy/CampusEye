import React, { useEffect, useRef, useState } from "react";
import { api } from "./api";

const navItems = [
  ["dashboard", "Dashboard", "⌂"],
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
        <span className="eyebrow">ATTENDANCE</span>
        <h3>Attendance overview</h3>
        <div className="quick-item"><b>{overview?.risk_distribution?.high ?? 0}</b><span><strong>Students needing attention</strong> based on attendance records.</span></div>
        <div className="quick-item"><b>{overview?.risk_distribution?.medium ?? 0}</b><span><strong>Students to keep an eye on</strong> based on recent attendance.</span></div>
        <div className="quick-item"><b>{overview?.average_attendance_percentage ?? 0}%</b><span><strong>Average attendance</strong> across registered students.</span></div>
      </div>
      <div className="panel quick-panel">
        <span className="eyebrow">DEPARTMENT ANALYTICS</span>
        <h3>Attendance by department</h3>
        {departments.length === 0
          ? <EmptyState text="Department analytics will appear after students are registered." />
          : departments.map((d) => <div className="quick-item" key={d.department}><b>{d.average_attendance_percentage}%</b><span><strong>{d.department}</strong> · {d.student_count} students · {d.high_risk_students} high risk</span></div>)}
      </div>
    </section>
  </>;
}

function StatCard({ label, value, icon }) { return <div className="stat-card"><div className="stat-icon">{icon}</div><div><span>{label}</span><strong>{value}</strong></div></div>; }
function AttendanceRow({ record }) { return <div className="attendance-row"><div className="avatar">{record.name?.charAt(0)?.toUpperCase() || "?"}</div><div className="row-main"><strong>{record.name}</strong><span>Roll {record.roll_no}</span></div><span className="present-badge">Present</span><time>{new Date(record.marked_at).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })}</time></div>; }

function RegisterPage({ onRegistered, onError }) {
  const [consent, setConsent] = useState(false);
  const [form, setForm] = useState({ rollNo: "", name: "", department: "", year: "" });
  const [files, setFiles] = useState([]);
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
    try {
      const data = new FormData();
      data.append("roll_no", form.rollNo);
      data.append("name", form.name);
      data.append("department", form.department);
      data.append("year", form.year);
      data.append("consent", String(consent));
      files.forEach((file) => data.append("files", file));
      const result = await api.registerMulti(data);
      if (!result.success) throw new Error(result.message);
      stopCamera();
      onRegistered("Student " + result.name + " (" + result.roll_no + ") registered with " + files.length + " face samples.");
      setForm({ rollNo: "", name: "", department: "", year: "" });
      setFiles([]);
    } catch (error) {
      onError(error.message);
    } finally {
      setBusy(false);
    }
  };

  const currentGuide = captureGuide[Math.min(files.length, 5)];
  const recommendedComplete = files.length >= 6;
  const nextStep = files.length < 6 ? captureGuide[files.length] : null;

  return <section className="form-layout">
    <div className="panel form-panel">
      <div className="panel-heading">
        <div><span className="eyebrow">STUDENT MANAGEMENT</span><h3>Register a student</h3></div>
      </div>
      <form onSubmit={submit}>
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
            <img src={URL.createObjectURL(file)} alt={"Enrollment sample " + (index + 1)} />
            <span>{index + 1}</span>
            <button type="button" onClick={() => removePhoto(index)} aria-label={"Remove sample " + (index + 1)}>×</button>
          </div>)}
        </div>}

        <div className="photo-requirement">
          <span>{files.length}/3 minimum · {recommendedComplete ? "6 recommended samples complete" : "6 recommended"}</span>
          <small>Keep the face sharp, well lit, and fully visible. Use modest angles rather than full profiles.</small>
        </div>

        <label><input type="checkbox" checked={consent} onChange={(event) => setConsent(event.target.checked)} required /> Informed biometric consent is documented, including purpose, retention, withdrawal and a non-biometric attendance alternative.</label>
        <button className="primary-button register-submit" disabled={busy || files.length < 3 || !consent}>
          {busy ? "Registering…" : files.length < 3 ? "Register Student · " + files.length + "/3 samples" : recommendedComplete ? "Register Student →" : "Register with " + files.length + " Samples →"}
        </button>
      </form>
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

function AttendancePage({ onResult, classrooms, students, onSetupCourses, onReview, allowDeviceCamera = true }) {
  const [classroomId, setClassroomId] = useState("");
  const [expectedStudentIds, setExpectedStudentIds] = useState([]);
  const [sections, setSections] = useState([]);
  const [cameras, setCameras] = useState([]);
  const [sectionId, setSectionId] = useState("");
  const [cameraId, setCameraId] = useState("");
  useEffect(() => {
    Promise.all([api.sections(), api.cameras()]).then(([s, c]) => { setSections(s); setCameras(c); }).catch((err) => setError(err.message));
  }, []);
  const [session, setSession] = useState(null);
  const [deviceCamera, setDeviceCamera] = useState(false);
  const [deviceModeOpen, setDeviceModeOpen] = useState(false);
  const [cctvFrameUrl, setCctvFrameUrl] = useState("");
  const [deviceBusy, setDeviceBusy] = useState(false);
  const [deviceResults, setDeviceResults] = useState([]);
  const [videoDevices, setVideoDevices] = useState([]);
  const [selectedDeviceId, setSelectedDeviceId] = useState("");
  const [attendanceCameraChooserOpen, setAttendanceCameraChooserOpen] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const videoRef = useRef(null);
  const streamRef = useRef(null);
  const scanTimerRef = useRef(null);
  const selectedRoom = classrooms.find((r) => String(r.id) === String(classroomId));
  const roomSections = sections.filter((item) => String(item.classroom_id) === String(classroomId));
  const roomCameras = cameras.filter((item) => item.enabled && String(item.classroom_id) === String(classroomId));

  useEffect(() => {
    // A single-room demo should be usable without setting up a CCTV course first.
    if (!classroomId && classrooms.length === 1) setClassroomId(String(classrooms[0].id));
  }, [classrooms, classroomId]);

  useEffect(() => () => stopDeviceCamera(), []);

  const refreshVideoDevices = async () => {
    if (!navigator.mediaDevices?.enumerateDevices) {
      setError("Camera device discovery is not supported in this browser.");
      return;
    }
    try {
      // Request permission first so browsers reveal device labels (including Phone Link).
      let permissionStream;
      try {
        permissionStream = await navigator.mediaDevices.getUserMedia({ video: true, audio: false });
      } catch {
        // enumerateDevices can still return devices even if permission has not been granted.
      }
      const devices = (await navigator.mediaDevices.enumerateDevices()).filter((device) => device.kind === "videoinput");
      setVideoDevices(devices);
      // Attendance should prefer Phone Link when available. Student registration
      // independently keeps its local-webcam-first default.
      const phoneCamera = devices.find((device) => /phone link|phone link camera|phone|mobile|connected camera/i.test(device.label));
      const preferred = phoneCamera || devices[0];
      setSelectedDeviceId((current) => current && devices.some((device) => device.deviceId === current)
        ? current
        : preferred?.deviceId || "");
      permissionStream?.getTracks().forEach((track) => track.stop());
      if (!devices.length) setError("No camera devices found. Check that Phone Link's connected camera is enabled in Windows, then refresh cameras.");
      else setError("");
    } catch (err) {
      setError(err.message || "Could not list available cameras.");
    }
  };

  useEffect(() => {
    let timer;
    if (session?.status === "running") {
      timer = setInterval(async () => {
        try { const all = await api.sessions(); const current = all.find((item) => item.id === session.id); if (current) setSession(current); } catch {}
      }, 3000);
    }
    return () => clearInterval(timer);
  }, [session?.id, session?.status]);

  useEffect(() => {
    if (!session?.id || !session.worker_running) {
      setCctvFrameUrl("");
      return undefined;
    }
    let active = true;
    let inFlight = false;
    let currentUrl = null;
    const loadFrame = async () => {
      if (inFlight) return;
      inFlight = true;
      try {
        const blob = await api.sessionFrame(session.id);
        if (!active) return;
        const nextUrl = URL.createObjectURL(blob);
        setCctvFrameUrl(nextUrl);
        if (currentUrl) URL.revokeObjectURL(currentUrl);
        currentUrl = nextUrl;
      } catch {
        // The worker may need a moment to connect and produce its first frame.
      } finally {
        inFlight = false;
      }
    };
    loadFrame();
    const timer = setInterval(loadFrame, 700);
    return () => {
      active = false;
      clearInterval(timer);
      if (currentUrl) URL.revokeObjectURL(currentUrl);
    };
  }, [session?.id, session?.worker_running]);

  const start = async () => {
    if (!classroomId || !cameraId || !sectionId || !expectedStudentIds.length) {
      setError("Choose a saved course section and a registered camera.");
      return;
    }
    setBusy(true); setError("");
    try { setSession(await api.startSession(classroomId, "", expectedStudentIds, sectionId, cameraId)); onResult({ ok: true, message: "CCTV attendance session started." }); }
    catch (err) { setError(err.message); onResult({ ok: false, message: err.message }); }
    finally { setBusy(false); }
  };

  const stop = async () => {
    if (!session) return;
    setBusy(true); setError("");
    try { const ended = await api.stopSession(session.id); setSession(ended); onResult({ ok: ended.status === "stopped", message: ended.status === "stopped" ? "Camera stopped. Review each student before approving attendance." : `CCTV session is ${ended.status}; absences were not finalized.` }); }
    catch (err) { setError(err.message); }
    finally { setBusy(false); }
  };

  const scanDeviceFrame = async () => {
    const video = videoRef.current;
    if (deviceBusy) return;
    if (!classroomId) {
      setError("Select a classroom before scanning attendance.");
      return;
    }
    if (!video || video.readyState < 2 || !video.videoWidth) {
      setError("Camera is still starting or has no video frame yet. Wait for the preview, then tap Scan Now again.");
      return;
    }
    setError("");
    setDeviceBusy(true);
    try {
      const canvas = document.createElement("canvas");
      canvas.width = video.videoWidth;
      canvas.height = video.videoHeight;
      canvas.getContext("2d").drawImage(video, 0, 0, canvas.width, canvas.height);
      const blob = await new Promise((resolve) => canvas.toBlob(resolve, "image/jpeg", 0.88));
      if (!blob) return;
      const result = await api.recognize(blob, classroomId || undefined);
      if (result.results?.length) {
        setDeviceResults((current) => {
          const merged = [...current];
          for (const item of result.results) {
            if (item.student_id && !merged.some((existing) => existing.student_id === item.student_id)) merged.push(item);
            else if (!item.student_id && merged.length === 0) merged.push(item);
          }
          return merged.slice(-12);
        });
      }
      if (result.success) onResult({ ok: true, message: result.results?.some((item) => item.attendance_marked) ? "Attendance updated from device camera." : "Camera scan completed." });
    } catch (err) {
      setError(err.message);
    } finally {
      setDeviceBusy(false);
    }
  };

  const startDeviceCamera = async (requestedDeviceId = selectedDeviceId) => {
    setError("");
    if (!navigator.mediaDevices?.getUserMedia) {
      setError("Camera access is not available in this browser.");
      return false;
    }
    let stream;
    try {
      stopDeviceCamera();
      if (requestedDeviceId) {
        try {
          stream = await navigator.mediaDevices.getUserMedia({
            video: { deviceId: { exact: requestedDeviceId }, width: { ideal: 1280 }, height: { ideal: 720 } },
            audio: false,
          });
        } catch (selectionError) {
          throw new Error("Could not open the selected camera. Refresh the camera list and select it again. " + selectionError.message);
        }
      } else {
        stream = await navigator.mediaDevices.getUserMedia({ video: { facingMode: "user", width: { ideal: 1280 }, height: { ideal: 720 } }, audio: false });
      }
      streamRef.current = stream;
      const video = videoRef.current;
      if (!video) throw new Error("The camera preview is not ready. Close the chooser and try again.");
      video.srcObject = stream;
      await video.play();
      // Phone Link cameras can take longer than a local webcam to deliver their first frame.
      if (video.readyState < 2) {
        await new Promise((resolve, reject) => {
          const timeout = window.setTimeout(() => reject(new Error("The selected camera opened but did not deliver a video frame. Keep Phone Link connected, then try again.")), 10000);
          const finish = () => { window.clearTimeout(timeout); video.removeEventListener("loadeddata", finish); resolve(); };
          video.addEventListener("loadeddata", finish, { once: true });
          if (video.readyState >= 2) finish();
        });
      }
      setDeviceCamera(true);
      setSelectedDeviceId(requestedDeviceId || "");
      return true;
    } catch (err) {
      if (stream) stream.getTracks().forEach((track) => track.stop());
      if (streamRef.current === stream) streamRef.current = null;
      setDeviceCamera(false);
      setError(err.name === "NotAllowedError" ? "Camera permission was denied. Allow camera access and try again." : err.message || "Could not access the device camera.");
      return false;
    }
  };

  const stopDeviceCamera = () => {
    if (scanTimerRef.current) {
      clearInterval(scanTimerRef.current);
      scanTimerRef.current = null;
    }
    if (streamRef.current) {
      streamRef.current.getTracks().forEach((track) => track.stop());
      streamRef.current = null;
    }
    if (videoRef.current) videoRef.current.srcObject = null;
    setDeviceCamera(false);
    setDeviceBusy(false);
  };

  return <section className="attendance-layout">
    <div className="camera-panel panel">
      <div className="camera-header">
        <div><span className="eyebrow">ATTENDANCE SESSION</span><h3>Attendance station</h3></div>
        <span className={"live-indicator " + ((session?.worker_running || deviceCamera) ? "on" : "")}><i />{session?.worker_running || deviceCamera ? "Camera session live" : "Camera session idle"}</span>
      </div>

      <Field label="Classroom" value={classroomId} disabled={busy || session?.status === "running" || deviceCamera || deviceBusy}
        onChange={(id) => {
          setClassroomId(id);
          // Course rosters and registered cameras belong to the selected room.
          setSectionId(""); setCameraId(""); setExpectedStudentIds([]); setDeviceResults([]); setError("");
        }} required>
        <option value="">{classrooms.length ? "Select classroom" : "Create a classroom first"}</option>
        {classrooms.map((room) => <option key={room.id} value={room.id}>Room {room.room_number} · {room.lecture}</option>)}
      </Field>

      <div className="attendance-mode-tabs">
        <button type="button" className={!deviceModeOpen ? "active" : ""} onClick={() => { stopDeviceCamera(); setDeviceModeOpen(false); setError(""); }}>CCTV Camera (Primary)</button>
        {allowDeviceCamera && <button type="button" className={deviceModeOpen ? "active" : ""} onClick={async () => { setDeviceModeOpen(true); await refreshVideoDevices(); setAttendanceCameraChooserOpen(true); }}>Device Camera (Demo)</button>}
      </div>

      {attendanceCameraChooserOpen && deviceModeOpen && <div className="modal-backdrop camera-chooser-backdrop" role="presentation">
        <section className="modal camera-chooser" role="dialog" aria-modal="true" aria-labelledby="attendance-camera-title">
          <button type="button" className="modal-close" aria-label="Close camera chooser" onClick={() => setAttendanceCameraChooserOpen(false)}>×</button>
          <span className="eyebrow">ATTENDANCE CAMERA</span>
          <h3 id="attendance-camera-title">Which camera do you want to use?</h3>
          <p>Select the camera you want to scan with. If Phone Link is enabled, it should appear here by its Windows/browser device name.</p>
          <label className="field">
            <span>Available cameras</span>
            <select value={selectedDeviceId} onChange={(event) => setSelectedDeviceId(event.target.value)}>
              {videoDevices.map((device, index) => <option key={device.deviceId || index} value={device.deviceId}>{device.label || "Camera " + (index + 1)}</option>)}
            </select>
          </label>
          {error && <div className="inline-error">{error}</div>}
          {!videoDevices.length && <p className="camera-chooser-note">No cameras detected. Check Windows camera settings and refresh the list.</p>}
          <div className="camera-chooser-actions">
            <button type="button" className="secondary-button" onClick={refreshVideoDevices}>↻ Refresh list</button>
            <button type="button" className="secondary-button" onClick={() => setAttendanceCameraChooserOpen(false)}>Cancel</button>
            <button type="button" className="primary-button" disabled={!selectedDeviceId || !classroomId} onClick={async () => { const started = await startDeviceCamera(selectedDeviceId); if (started) setAttendanceCameraChooserOpen(false); }}>Use this camera</button>
          </div>
        </section>
      </div>}

      {deviceModeOpen ? <div className="device-attendance">
        <div className="field-grid">
          <label className="field">
            <span>Camera source</span>
            <select value={selectedDeviceId} onChange={(event) => {
              const nextId = event.target.value;
              setSelectedDeviceId(nextId);
              if (deviceCamera) startDeviceCamera(nextId);
            }}>
              {videoDevices.length === 0 && <option value="">No cameras detected</option>}
              {videoDevices.map((device, index) => <option key={device.deviceId || index} value={device.deviceId}>{device.label || "Camera " + (index + 1)}</option>)}
            </select>
          </label>
          <div className="field">
            <span>Camera controls</span>
            <button type="button" className="secondary-button" onClick={refreshVideoDevices}>↻ Refresh cameras</button>
          </div>
        </div>
        {!deviceCamera && <div className="camera-actions"><button type="button" className="primary-button" onClick={() => startDeviceCamera(selectedDeviceId)} disabled={!videoDevices.length || !classroomId}>Start selected camera</button></div>}
        <div className="device-camera-frame">
          <video ref={videoRef} autoPlay playsInline muted />
          <span className="camera-corner top-left" /><span className="camera-corner top-right" />
          <span className="camera-corner bottom-left" /><span className="camera-corner bottom-right" />
          <div className="device-camera-overlay"><span>LIVE</span><small>Ready for manual scan</small></div>
        </div>
        <div className="device-camera-info">
          <div><strong>{selectedRoom ? "Room " + selectedRoom.room_number : "No classroom selected"}</strong><span>{selectedRoom ? selectedRoom.lecture : "Select a classroom to associate attendance with a room."}</span></div>
          <span className="camera-count">{deviceResults.length} recognized</span>
        </div>
        <div className="camera-actions">
          <button type="button" className="secondary-button" onClick={stopDeviceCamera}>Stop Camera</button>
          <button type="button" className="primary-button" onClick={scanDeviceFrame} disabled={deviceBusy || !classroomId || !deviceCamera}>{deviceBusy ? "Scanning…" : "Scan Now"}</button>
        </div>
        {deviceResults.length > 0 && <div className="device-results">
          <span className="eyebrow">RECENT RECOGNITION</span>
          {deviceResults.map((item, index) => <div className="device-result" key={(item.student_id || "unknown") + "-" + index}>
            <span className={"result-dot " + (item.recognized ? "recognized" : "unknown")} />
            <div><strong>{item.recognized ? item.name || item.roll_no : "Unknown face"}</strong><small>{item.recognized ? (item.roll_no || "") : "No attendance recorded"}</small></div>
            <em>{item.attendance_marked ? "Marked" : item.recognized ? "Already marked" : "Rejected"}</em>
          </div>)}
        </div>}
      </div> : <>
        <div className="field-grid">
          <Field label="Course section" value={sectionId} disabled={!classroomId || !roomSections.length || busy || session?.status === "running"}
            onChange={(id) => { setSectionId(id); const section = roomSections.find((item) => String(item.id) === id); setExpectedStudentIds(section?.student_ids || []); }} required>
            <option value="">{roomSections.length ? "Select a saved course section" : "No course section configured for this classroom"}</option>
            {roomSections.map((item) => <option key={item.id} value={item.id}>{item.course} · {item.section} · {item.start_time}–{item.end_time}</option>)}
          </Field>
          <Field label="Registered CCTV camera" value={cameraId} onChange={setCameraId} disabled={!classroomId || !roomCameras.length || busy || session?.status === "running"} required>
            <option value="">{roomCameras.length ? "Select camera" : "No RTSP camera registered for this classroom"}</option>
            {roomCameras.map((item) => <option key={item.id} value={item.id}>{item.name}</option>)}
          </Field>
          <p>{expectedStudentIds.length} enrolled students. CCTV attendance requires a saved course roster and an RTSP camera, followed by teacher review.</p>
        </div>
        {classroomId && (!roomSections.length || !roomCameras.length) && <div className="notice">
          <div><strong>CCTV setup is incomplete for this classroom.</strong>
            <p>{!roomSections.length && "Save a course section and select its enrolled students. "}{!roomCameras.length && "Register the classroom's RTSP camera. "}
              {allowDeviceCamera && "For a laptop webcam or Phone Link, use Device Camera (Demo); course and RTSP setup are not required."}</p>
            {onSetupCourses ? <button type="button" className="secondary-button" onClick={onSetupCourses}>Open Courses &amp; Cameras</button> : <p>Ask an administrator to configure this classroom's course and camera.</p>}
          </div>
        </div>}
        <div className="camera-frame">{cctvFrameUrl ? <img className="cctv-live-frame" src={cctvFrameUrl} alt="Live CCTV camera preview" /> : <div className="camera-placeholder"><div className="camera-icon">{session?.worker_running ? "●" : "◉"}</div><strong>{selectedRoom ? "Room " + selectedRoom.room_number + " · " + selectedRoom.lecture : "No classroom selected"}</strong><span>{session?.worker_running ? "Connecting to camera preview…" : "Start a CCTV session to view the live camera."}</span></div>}</div>
        {error && <div className="inline-error">{error}</div>}
        <div className="camera-actions">{!session || session.status !== "running" ? <button className="primary-button" onClick={start} disabled={busy || !classroomId || !cameraId || !sectionId || !expectedStudentIds.length}>{busy ? "Connecting…" : "Start CCTV Attendance"}</button> : <button className="secondary-button" onClick={stop} disabled={busy}>{busy ? "Stopping…" : "Stop Session"}</button>}</div>
        {session && <div className={"recognition-result " + (session.worker_running ? "success" : "failure")}><div className="result-icon">{session.worker_running ? "✓" : "!"}</div><div><span>{session.worker_running ? "SESSION ACTIVE" : session.status === "failed" ? "CAMERA FAILED" : session.status === "incomplete" ? "SESSION INCOMPLETE" : "SESSION STOPPED"}</span><strong>Session #{session.id}</strong><small>{new Date(session.started_at).toLocaleString()} · status: {session.status}</small></div></div>}
      </>}
      <button type="button" className="secondary-button" onClick={onReview}>Open Teacher Review</button>
      {error && (deviceCamera || deviceModeOpen) && <div className="inline-error">{error}</div>}
    </div>
    <div className="panel station-info">
      <span className="eyebrow">SELECTED CLASSROOM</span><h3>{selectedRoom ? "Room " + selectedRoom.room_number : "No classroom selected"}</h3>
      {selectedRoom ? <><p><strong>{selectedRoom.lecture}</strong> · {selectedRoom.start_time}–{selectedRoom.end_time}</p><div className="quick-item"><b>{selectedRoom.present_today}</b><span>students present today</span></div>{selectedRoom.present_students.slice(0, 8).map((s) => <div className="quick-item" key={s.student_id}><b>✓</b><span><strong>{s.name}</strong> · {s.roll_no}</span></div>)}</> : <p>{classrooms.length ? "Select a classroom above before marking attendance." : "Create a classroom, then select it before marking attendance."}</p>}
    </div>
  </section>;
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
    {selected && <div className="modal-backdrop" onClick={() => setSelected(null)}><div className="modal" onClick={(e) => e.stopPropagation()}><button className="modal-close" onClick={() => setSelected(null)}>×</button><span className="eyebrow">STUDENT PROFILE</span><h3>{selected.name}</h3><p>Roll {selected.roll_no} · {selected.department} · {selected.year}</p><div className="modal-actions"><button className="secondary-button danger-button" onClick={() => deleteStudent(selected)} disabled={busy}>{busy ? "Deleting…" : "Delete Student"}</button></div>
      {busy ? <p>Loading attendance profile…</p> : analytics?.error ? <div className="inline-error">{analytics.error}</div> : analytics && <div className="student-insights">
        <div className="stat-grid"><StatCard label="Attendance" value={analytics.attendance_percentage + "%"} icon="↗" /><StatCard label="Risk" value={analytics.risk_level.toUpperCase()} icon="!" /><StatCard label="Recent 10" value={analytics.recent_attendance_percentage + "%"} icon="◷" /><StatCard label="Late" value={analytics.late_count} icon="⌁" /></div>
        <div className="quick-item"><b>Recovery</b><span>{analytics.classes_needed_for_75_percent === 0 ? "Already at 75%." : analytics.classes_needed_for_75_percent + " consecutive classes needed to reach 75%."}</span></div>
        {analytics.common_absence_weekday && <div className="quick-item"><b>Pattern</b><span>Most recorded absences occur on <strong>{analytics.common_absence_weekday}</strong>.</span></div>}
        <div className="panel"><span className="eyebrow">ATTENDANCE NOTES</span>{analytics.insights.map((insight) => <p key={insight}>• {insight}</p>)}</div>
        <div className="history-count">{selectedRecords.length} attendance record{selectedRecords.length === 1 ? "" : "s"}</div>
        {selectedRecords.length ? selectedRecords.map((record) => <AttendanceRow key={record.id} record={record} />) : <EmptyState text="No attendance records yet." />}
      </div>}
    </div></div>}</section>;
}
function ReportsPage({ attendance, students, loading }) {
  const [date, setDate] = useState(""); const [rollNo, setRollNo] = useState("");
  const filtered = attendance.filter((record) => (!date || record.attendance_date === date) && (!rollNo || record.roll_no.toLowerCase().includes(rollNo.trim().toLowerCase())));
  const presentStudents = new Set(filtered.filter((record) => record.status === "present").map((record) => record.student_id)); const graded = filtered.filter((record) => record.reviewed && ["present", "late", "absent"].includes(record.status)); const rate = graded.length ? Math.round(100 * graded.filter((record) => ["present", "late"].includes(record.status)).length / graded.length) : 0;
  const exportCsv = () => { const header = ["Date", "Roll Number", "Name", "Status", "Marked At"]; const rows = filtered.map((record) => [record.attendance_date, record.roll_no, record.name, record.status, record.marked_at]); const csv = [header, ...rows].map((row) => row.map((value) => `"${String(value ?? "").replaceAll('"', '""')}"`).join(",")).join("\n"); const blob = new Blob([csv], { type: "text/csv;charset=utf-8;" }); const url = URL.createObjectURL(blob); const link = document.createElement("a"); link.href = url; link.download = `campuseye-attendance-${date || "all"}.csv`; link.click(); URL.revokeObjectURL(url); };
  return <section><div className="panel report-toolbar"><div><span className="eyebrow">ATTENDANCE REPORTS</span><h3>Search and review records</h3><p>Filter attendance by date or roll number, then export the current result set.</p></div><div className="report-filters"><label className="field"><span>Date</span><input type="date" value={date} onChange={(e) => setDate(e.target.value)} /></label><label className="field"><span>Roll number</span><input value={rollNo} onChange={(e) => setRollNo(e.target.value)} placeholder="Search roll number" /></label><button className="secondary-button" onClick={() => { setDate(""); setRollNo(""); }}>Clear</button><button className="primary-button" onClick={exportCsv} disabled={!filtered.length}>Export CSV</button></div></div><section className="stat-grid"><StatCard label="Matching Records" value={loading ? "—" : filtered.length} icon="▤" /><StatCard label="Students Present" value={loading ? "—" : presentStudents.size} icon="✓" /><StatCard label="Reviewed Lecture Rate" value={loading ? "—" : `${rate}%`} icon="↗" /><StatCard label="Registered Students" value={loading ? "—" : students.length} icon="◌" /></section><div className="panel"><div className="panel-heading"><div><span className="eyebrow">RESULTS</span><h3>Attendance records</h3></div><span className="count-badge">{filtered.length}</span></div>{filtered.length === 0 ? <EmptyState text="No attendance records match these filters." /> : <div className="table-wrap"><table><thead><tr><th>Date</th><th>Student</th><th>Roll number</th><th>Status</th><th>Marked at</th></tr></thead><tbody>{filtered.map((record) => <tr key={record.id}><td>{record.attendance_date}</td><td>{record.name}</td><td>{record.roll_no}</td><td><span className="present-badge">{record.status}</span></td><td>{new Date(record.marked_at).toLocaleString()}</td></tr>)}</tbody></table></div>}</div></section>;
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
  const [profile, setProfile] = useState({ name: "", roll_no: "", department: "", year: "" });
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");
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
    setBusy(true);
    try {
      if (registering) {
        const result = await api.registerAccount({ username: normalizedUsername, password, role, ...(role === "student" ? profile : {}), ...(role === "admin" ? { admin_token: adminToken } : {}) });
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
  return <div className="login-shell"><div className="panel login-card"><div className="brand-mark">CE</div><span className="eyebrow">CAMPUSEYE</span><h1>{registering ? "Create your account" : "Welcome back"}</h1>
    <p>{registering ? "Students can sign in immediately. Teacher registrations require administrator approval." : "Choose your role to access your workspace."}</p>
    <form onSubmit={submit}>
      <Field label={registering ? "Register as" : "Sign in as"} value={role} onChange={(value) => { setRole(value); setAdminToken(""); setError(""); }} disabled={busy} required><option value="student">Student</option><option value="teacher">Teacher</option><option value="admin">Admin</option></Field>
      <label className="field"><span>Username</span><input value={username} onChange={(e) => setUsername(e.target.value)} maxLength={100} autoComplete="username" disabled={busy} required /></label>
      {registering && role === "student" && <><p>Use a new roll number. If your student profile already exists, ask an administrator to create and link your login.</p>{[["name", "Full name"], ["roll_no", "Roll number"], ["department", "Department"], ["year", "Year"]].map(([key, label]) => <Field key={key} label={label} value={profile[key]} onChange={(value) => setProfile({ ...profile, [key]: value })} disabled={busy} required />)}</>}
      <label className="field"><span>{registering ? "Password (at least 12 characters)" : "Password"}</span><input type="password" value={password} onChange={(e) => setPassword(e.target.value)} minLength={registering ? 12 : undefined} maxLength={200} autoComplete={registering ? "new-password" : "current-password"} disabled={busy} required /></label>
      {registering && <label className="field"><span>Confirm password</span><input type="password" value={confirmPassword} onChange={(e) => setConfirmPassword(e.target.value)} autoComplete="new-password" disabled={busy} required /></label>}
      {registering && role === "admin" && <label className="field"><span>Administrator registration token</span><input type="password" value={adminToken} onChange={(e) => setAdminToken(e.target.value)} autoComplete="off" disabled={busy} required /></label>}
      {error && <div role="alert" className="inline-error">{error}</div>}{message && <div role="status" className="inline-error inline-success">{message}</div>}
      <button className="primary-button" disabled={busy}>{busy ? "Please wait…" : registering ? "Create account" : "Sign in"}</button>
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
  const [error, setError] = useState("");
  const [notice, setNotice] = useState(null);
  useEffect(() => {
    let active = true;
    let pending = false;
    // Prevent overlapping refreshes and discard responses after logout/unmount.
    const load = async () => {
      if (pending) return;
      pending = true;
      try {
        const result = role === "student" ? await api.portal() : await Promise.all([api.classrooms(), api.sections(), api.sessions()]);
        if (active) { setData(result); setError(""); }
      } catch (err) { if (active) setError(err.message); }
      finally { pending = false; }
    };
    load();
    const timer = setInterval(load, 15000);
    return () => { active = false; clearInterval(timer); };
  }, [role]);
  const signOut = () => {
    sessionStorage.removeItem("campuseye_access_token");
    sessionStorage.removeItem("campuseye_username");
    onLogout();
  };
  const student = role === "student";
  const analytics = student ? data?.analytics : null;
  const courses = data ? (student ? data.courses || [] : data[1]) : [];
  const days = (value) => String(value).split(",").map((day) => ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"][Number(day)]).filter(Boolean).join(", ");
  return <main className="main-content role-workspace">
    <header className="role-header"><div><span className="eyebrow">CAMPUSEYE · {student ? "STUDENT" : "TEACHER"}</span><h1>{student ? "My attendance" : "Teacher dashboard"}</h1><p>Welcome, {analytics?.name || username}</p></div><button className="secondary-button" onClick={signOut}>Sign out</button></header>
    {!student && <nav className="attendance-mode-tabs" aria-label="Teacher workspace">
      {[["dashboard", "Overview"], ["courses", "My courses"], ["attendance", "Mark attendance"], ["review", "Review attendance"]].map(([key, label]) => <button key={key} className={page === key ? "active" : ""} onClick={() => { setPage(key); setNotice(null); }}>{label}</button>)}
    </nav>}
    {error && <p role="alert" className="inline-error">{error}</p>}
    {notice && <p role="status" className={"inline-error " + (notice.ok ? "inline-success" : "")}>{notice.message}</p>}
    {!data && !error && <p role="status">Loading your workspace…</p>}
    {data && (student || page === "dashboard") && <>
      <section className="stat-grid">
        {student ? <><StatCard label="Reviewed attendance" value={analytics.total_records ? `${analytics.attendance_percentage}%` : "—"} icon="↗" /><StatCard label="Reviewed lectures" value={analytics.total_records} icon="▤" /><StatCard label="Present (including late)" value={analytics.present_count} icon="✓" /><StatCard label="Absent" value={analytics.absent_count} icon="◌" /></> : <><StatCard label="Assigned courses" value={courses.length} icon="▤" /><StatCard label="Assigned classrooms" value={data[0].length} icon="▦" /><StatCard label="Live sessions" value={data[2].filter((row) => row.status === "running").length} icon="◉" /><StatCard label="Awaiting lecture approval" value={data[2].filter((row) => row.status !== "running" && row.status !== "reviewed").length} icon="✓" /></>}
      </section>
      <section className="panel"><h2>{student ? "My courses" : "Assigned courses & rosters"}</h2>
        {!courses.length ? <EmptyState text={student ? "You are not enrolled in any courses yet. Contact your administrator." : "No courses are assigned to your account yet. Ask an administrator to assign a course, roster, and camera."} /> : <div className="table-wrap"><table><thead><tr><th>Course</th><th>Section</th><th>Schedule</th>{!student && <th>Enrolled students</th>}</tr></thead><tbody>{courses.map((course) => <tr key={course.id}><td>{course.course}</td><td>{course.section}</td><td>{days(course.weekdays)} · {course.start_time}–{course.end_time}</td>{!student && <td>{course.student_ids.length}</td>}</tr>)}</tbody></table></div>}
      </section>
      {student && <section className="panel"><h2>My attendance history</h2><p>Percentages include reviewed lectures only. Pending lectures, excused attendance, and device-camera demo marks are excluded.</p>
        {!data.records.length ? <EmptyState text="No attendance records yet." /> : <div className="table-wrap"><table><thead><tr><th>Date</th><th>Lecture</th><th>Status</th><th>Approval</th></tr></thead><tbody>{data.records.map((row, index) => <tr key={index}><td>{row.date}</td><td>{row.session_id ? `Lecture ${row.session_id}` : "Device camera"}</td><td>{row.status}</td><td>{row.session_id ? (row.reviewed ? "Reviewed" : "Awaiting approval") : "Demo record"}</td></tr>)}</tbody></table></div>}
      </section>}
    </>}
    {data && !student && page === "courses" && <TeacherCourses username={username} />}
    {data && !student && page === "attendance" && <AttendancePage classrooms={data[0]} students={[]} allowDeviceCamera={false} onReview={() => setPage("review")} onResult={setNotice} />}
    {data && !student && page === "review" && <TeacherReviewPage />}
  </main>;
}

/** Review remains explicit: no face candidate or missed detection becomes a final mark. */
function SessionReview() {
  const [sessions, setSessions] = useState([]);
  const [id, setId] = useState("");
  const [records, setRecords] = useState([]);
  const [events, setEvents] = useState([]);
  const [history, setHistory] = useState([]);
  const [reasons, setReasons] = useState({});
  const selectionRef = useRef(id);
  selectionRef.current = id;
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState("");
  const reload = async (sessionId = id) => {
    const all = await api.sessions();
    setSessions(all);
    if (sessionId) {
      const [attendance, evidence, reviews] = await Promise.all([api.sessionAttendance(sessionId), api.sessionEvents(sessionId), api.reviews(sessionId)]);
      // Ignore an old request if the teacher selected another lecture meanwhile.
      if (String(selectionRef.current) !== String(sessionId)) return;
      setRecords(attendance.records); setEvents(evidence); setHistory(reviews);
    }
  };
  useEffect(() => {
    let active = true;
    const load = async () => { if (active) try { await reload(); } catch (err) { if (active) setError(err.message); } };
    load(); const timer = setInterval(load, 5000);
    return () => { active = false; clearInterval(timer); };
  }, [id]);
  const act = async (action) => {
    setBusy(true); setError(""); setMessage("");
    try { const result = await action(); setMessage(result.status === "reviewed" ? "Lecture approved successfully." : result.status === "camera_stopped" ? "Camera stopped. Review every student before approving the lecture." : "Attendance decision saved successfully."); await reload(); } catch (err) { setError(err.message); } finally { setBusy(false); }
  };
  const selected = sessions.find((item) => String(item.id) === String(id));
  return <section className="panel"><h2>Teacher review</h2><p>Verify physical attendance using classroom observations or a roll call. Unknown, occluded, missed, or spoofed faces require a human decision. Liveness detection is future work.</p>
    <Field label="Lecture" value={id} onChange={(value) => { setId(value); setRecords([]); setEvents([]); setHistory([]); }}><option value="">Choose a session</option>{sessions.map((item) => <option key={item.id} value={item.id}>#{item.id} · {new Date(item.started_at).toLocaleString()} · {item.status}</option>)}</Field>
    {sessions.length === 0 && <p>No CCTV lecture sessions yet. To review browser-camera attendance, select Device camera attendance above.</p>}
    {message && <div role="status" className="inline-error inline-success">{message}</div>}
    {error && <p className="inline-error">{error}</p>}
    {/* A running lecture remains recoverable after navigation or a page reload. */}
    {selected?.status === "running" && <button className="secondary-button" disabled={busy} onClick={() => act(async () => { await api.stopSession(id); return { status: "camera_stopped" }; })}>Stop camera to review attendance</button>}
    {records.map((row) => <div className="panel" key={row.student_id}><strong>{row.roll_no} · {row.name} · {row.status}</strong>
      <p>{events.some((event) => event.student_id === row.student_id) ? "Face candidate recorded; verify identity and physical presence." : "No identity evidence. Do not infer absence from the camera."}</p>
      <input aria-label={`Review reason for ${row.name}`} placeholder="Reason / how attendance was verified" maxLength={500} value={reasons[row.student_id] || ""} onChange={(event) => setReasons({ ...reasons, [row.student_id]: event.target.value })} />
      {["present", "absent", "excused"].map((status) => <button type="button" className="secondary-button" key={status} disabled={busy || selected?.status === "running" || (reasons[row.student_id] || "").trim().length < 5} onClick={() => act(() => api.review(id, row.student_id, status, reasons[row.student_id]))}>{status}</button>)}
    </div>)}
    {id && <button className="primary-button" disabled={busy || selected?.status === "running"} onClick={() => act(() => api.approve(id))}>Approve reviewed lecture</button>}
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
      <Field label="Password (12+ characters)" type="password" value={account.password} onChange={(value) => setAccount({ ...account, password: value })} required />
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

/** Keep daily demo corrections separate from reviewed academic lecture sessions. */
function TeacherReviewPage({ onChanged }) {
  const [mode, setMode] = useState("device");
  return <section className="panel"><h2>Teacher Review</h2>
    <div className="attendance-mode-tabs"><button className={mode === "device" ? "active" : ""} onClick={() => setMode("device")}>Device camera attendance</button><button className={mode === "cctv" ? "active" : ""} onClick={() => setMode("cctv")}>CCTV lecture sessions</button></div>
    {mode === "device" ? <DeviceAttendanceReview onChanged={onChanged} /> : <SessionReview />}
  </section>;
}

function DeviceAttendanceReview({ onChanged }) {
  const [records, setRecords] = useState([]);
  const [reasons, setReasons] = useState({});
  const [message, setMessage] = useState(null);
  const [busy, setBusy] = useState(false);
  const [loading, setLoading] = useState(true);
  const reload = async () => { setRecords(await api.deviceReviews()); };
  useEffect(() => { reload().catch((err) => setMessage({ type: "error", text: err.message })).finally(() => setLoading(false)); }, []);
  const [reasonErrors, setReasonErrors] = useState({});
  const reasonInputs = useRef({});
  const review = async (row, status) => {
    // Keep invalid actions actionable: explain the missing audit reason and
    // focus its field instead of leaving an apparently unresponsive button.
    const reason = (reasons[row.id] || "").trim();
    if (reason.length < 5) {
      setReasonErrors((current) => ({ ...current, [row.id]: "Enter at least 5 characters explaining how attendance was verified." }));
      reasonInputs.current[row.id]?.focus();
      return;
    }
    setReasonErrors((current) => ({ ...current, [row.id]: "" }));
    setBusy(true); setMessage(null);
    try {
      await api.reviewDevice(row.id, status, reason);
      setMessage({ type: "success", text: `Review saved for ${row.name}: ${status}.` });
      try { await reload(); } catch (err) { setMessage({ type: "error", text: "Review saved, but the list could not refresh: " + err.message }); }
      onChanged?.();
    } catch (err) { setMessage({ type: "error", text: err.message }); } finally { setBusy(false); }
  };
  return <section><p>Review existing browser-camera marks here. These daily demo records remain separate from lecture percentages. Confirm physical attendance before saving a decision.</p>
    {message && <div role="status" className={"inline-error " + (message.type === "success" ? "inline-success" : "")}>{message.text}</div>}
    {loading ? <p>Loading attendance…</p> : records.length === 0 ? <p>No device-camera attendance records are available for your assigned students. CCTV attendance is under the other tab.</p> : records.map((row) => <div className="panel" key={row.id}>
      <h3>{row.name} · {row.roll_no}</h3><p>Room {row.room} · {row.date} · {row.status} · {row.reviewed ? "Reviewed" : "Awaiting teacher review"}</p>
      {row.reviewed && <p>Last reviewed by {row.actor}: {row.reason}</p>}
      <label className="field review-reason"><span>How was attendance verified?</span>
        <input ref={(element) => { if (element) reasonInputs.current[row.id] = element; else delete reasonInputs.current[row.id]; }} aria-label={`Review reason for ${row.name}`} aria-describedby={`review-help-${row.id}`} aria-invalid={Boolean(reasonErrors[row.id])} placeholder="For example: Confirmed during classroom roll call" maxLength={500} disabled={busy} value={reasons[row.id] || ""} onChange={(event) => { setReasons((current) => ({ ...current, [row.id]: event.target.value })); setReasonErrors((current) => ({ ...current, [row.id]: "" })); }} />
      </label>
      <p id={`review-help-${row.id}`} className={reasonErrors[row.id] ? "inline-error" : "review-help"} role={reasonErrors[row.id] ? "alert" : undefined}>{reasonErrors[row.id] || "A reason of at least 5 characters is required before confirming attendance."}</p>
      <div className="camera-actions">{["present", "absent", "excused"].map((status) => <button type="button" key={status} className="secondary-button" disabled={busy} onClick={() => review(row, status)}>{busy ? "Saving…" : `Confirm ${status}`}</button>)}</div>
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
  return <section className="panel"><h2>My courses & rosters</h2><p>Create a course to assign it to yourself. Changes take effect immediately. Administrators can view and reassign all courses.</p>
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

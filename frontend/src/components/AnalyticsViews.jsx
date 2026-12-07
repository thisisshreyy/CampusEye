import React, { useEffect, useState } from "react";
import ThemeSwitcher from "./ThemeSwitcher";
import { api } from "../api";
import {
  DonutChart,
  BarChart,
  SessionAttendanceChart,
  ProgressRing,
  CriteriaAnalyzer,
  CollegeTimetableGrid,
} from "./Charts";

/** Teacher detailed analytics modal for Admin drill-down */
export function TeacherDetailModal({ username, onClose }) {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    let active = true;
    api
      .teacherAnalytics(username)
      .then((res) => {
        if (active) setData(res);
      })
      .catch((err) => {
        if (active) setError(err.message);
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [username]);

  return (
    <div className="modal-backdrop" onClick={onClose}>
      <div
        className="modal modal-large"
        onClick={(e) => e.stopPropagation()}
        role="dialog"
        aria-modal="true"
      >
        <button className="modal-close" onClick={onClose} aria-label="Close modal">
          ×
        </button>
        <span className="eyebrow">TEACHER PERFORMANCE & CLASS ANALYSIS</span>
        <h3>Analysis for {username}</h3>
        <p>
          Classroom attendance and student participation for courses registered by this teacher.
        </p>

        {loading && <p role="status">Loading teacher class analytics…</p>}
        {error && <div className="inline-error">{error}</div>}

        {data && (
          <div className="teacher-detail-content">
            <div className="stat-grid" style={{ marginBottom: 20 }}>
              <div className="stat-card">
                <div className="stat-icon">▤</div>
                <div>
                  <span>Assigned Courses</span>
                  <strong>{data.total_courses}</strong>
                </div>
              </div>
              <div className="stat-card">
                <div className="stat-icon">◌</div>
                <div>
                  <span>Total Enrolled</span>
                  <strong>
                    {data.courses.reduce((sum, c) => sum + c.enrolled_students, 0)}
                  </strong>
                </div>
              </div>
              <div className="stat-card">
                <div className="stat-icon">◉</div>
                <div>
                  <span>Conducted Sessions</span>
                  <strong>
                    {data.courses.reduce((sum, c) => sum + c.finalized_sessions, 0)}
                  </strong>
                </div>
              </div>
            </div>

            {data.courses.length === 0 ? (
              <div className="empty-state">
                <span>○</span>
                <p>No courses registered for this teacher yet.</p>
              </div>
            ) : (
              data.courses.map((course) => (
                <div key={course.section_id} className="panel" style={{ marginBottom: 20 }}>
                  <div className="panel-heading">
                    <div>
                      <span className="eyebrow">
                        ROOM {course.classroom_id} · {course.section}
                      </span>
                      <h3>{course.course}</h3>
                      <p>
                        {course.enrolled_students} total students registered for this class ·{" "}
                        {course.finalized_sessions} conducted lecture(s)
                      </p>
                    </div>
                    <span
                      className="pill"
                      style={{
                        background:
                          course.overall_attendance_rate >= 75
                            ? "rgba(34,197,94,0.15)"
                            : "rgba(239,68,68,0.15)",
                        color:
                          course.overall_attendance_rate >= 75 ? "#22c55e" : "#ef4444",
                        border: "none",
                        fontSize: 13,
                      }}
                    >
                      {course.overall_attendance_rate}% Overall Attendance
                    </span>
                  </div>

                  <h4 style={{ margin: "14px 0 6px", fontSize: 13, color: "var(--muted)" }}>
                    STUDENTS PRESENT OUT OF TOTAL REGISTERED ({course.enrolled_students} REGISTERED)
                  </h4>
                  <SessionAttendanceChart sessions={course.session_history} />

                  {course.session_history.length > 0 && (
                    <div className="table-wrap" style={{ marginTop: 16 }}>
                      <table>
                        <thead>
                          <tr>
                            <th>Lecture Date</th>
                            <th>Conducted Time</th>
                            <th>Present / Registered</th>
                            <th>Attendance %</th>
                            <th>Absent Students</th>
                          </tr>
                        </thead>
                        <tbody>
                          {course.session_history.map((s) => (
                            <tr key={s.session_id}>
                              <td>{s.date}</td>
                              <td>{new Date(s.started_at).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })}</td>
                              <td>
                                <strong>
                                  {s.present} / {s.expected} present
                                </strong>
                              </td>
                              <td>
                                <span
                                  className="present-badge"
                                  style={{
                                    backgroundColor:
                                      s.rate >= 75
                                        ? "rgba(34,197,94,0.15)"
                                        : "rgba(239,68,68,0.15)",
                                    color: s.rate >= 75 ? "#22c55e" : "#ef4444",
                                  }}
                                >
                                  {s.rate}%
                                </span>
                              </td>
                              <td>{s.absent} absent</td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  )}
                </div>
              ))
            )}
          </div>
        )}
      </div>
    </div>
  );
}

/** Student detailed analytics modal for Admin drill-down with 75% rule */
export function StudentDetailModal({ studentId, studentName, onClose }) {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    let active = true;
    api
      .adminStudentDetail(studentId)
      .then((res) => {
        if (active) setData(res);
      })
      .catch((err) => {
        if (active) setError(err.message);
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [studentId]);

  return (
    <div className="modal-backdrop" onClick={onClose}>
      <div
        className="modal modal-large"
        onClick={(e) => e.stopPropagation()}
        role="dialog"
        aria-modal="true"
      >
        <button className="modal-close" onClick={onClose} aria-label="Close modal">
          ×
        </button>
        <span className="eyebrow">INDIVIDUAL STUDENT ATTENDANCE & 75% ANALYSIS</span>
        <h3>{data?.name || studentName}</h3>
        <p>
          Roll {data?.roll_no} · {data?.department} · {data?.year}
        </p>

        {loading && <p role="status">Calculating student attendance and 75% recovery criteria…</p>}
        {error && <div className="inline-error">{error}</div>}

        {data && (
          <div className="student-detail-content">
            {/* 75% Criteria Analyzer Card */}
            <CriteriaAnalyzer
              attendancePercentage={data.attendance_percentage}
              attended={data.present_count}
              conducted={data.total_records}
              neededFor75={data.classes_needed_for_75_percent}
            />

            <div className="content-grid" style={{ marginBottom: 20 }}>
              <div className="panel" style={{ display: "flex", flexDirection: "column", alignItems: "center" }}>
                <span className="eyebrow">OVERALL ATTENDANCE SPREAD</span>
                <DonutChart
                  size={170}
                  strokeWidth={20}
                  centerValue={`${data.attendance_percentage}%`}
                  centerLabel="Overall Rate"
                  data={[
                    { label: "Present", value: data.present_count - data.late_count, color: "#22c55e" },
                    { label: "Late", value: data.late_count, color: "#f59e0b" },
                    { label: "Absent", value: data.absent_count, color: "#ef4444" },
                  ]}
                />
              </div>

              <div className="panel quick-panel">
                <span className="eyebrow">ATTENDANCE INSIGHTS</span>
                <h3>Behavioral Patterns</h3>
                <div className="quick-item">
                  <b>{data.current_attendance_streak}</b>
                  <span>
                    Current lecture attendance streak{" "}
                    {data.current_attendance_streak >= 3 ? "(Consistent!)" : ""}
                  </span>
                </div>
                {data.common_absence_weekday && (
                  <div className="quick-item">
                    <b>{data.common_absence_weekday}</b>
                    <span>Most recorded absences occur on this weekday.</span>
                  </div>
                )}
                <div className="quick-item">
                  <b>{data.classes_needed_for_85_percent}</b>
                  <span>Lectures needed to achieve honors 85% attendance.</span>
                </div>
              </div>
            </div>

            {/* Per-Course Breakdown */}
            <div className="panel">
              <span className="eyebrow">SUBJECT-WISE ATTENDANCE BREAKDOWN</span>
              <h3>Course Attendance vs 75% Requirement</h3>
              <p>
                Each enrolled subject tracked against conducted lectures by teachers and administrators.
              </p>

              {data.course_breakdown && data.course_breakdown.length > 0 && (
                <BarChart
                  height={170}
                  unit="%"
                  data={data.course_breakdown.map((c) => ({
                    label: c.course.length > 15 ? c.course.slice(0, 14) + "…" : c.course,
                    sublabel: c.section,
                    value: c.attendance_percentage,
                    max: 100,
                    details: `${c.attended}/${c.total_lectures} attended`,
                  }))}
                />
              )}

              <div className="course-analytics-grid" style={{ marginTop: 18 }}>
                {data.course_breakdown?.map((course) => (
                  <div key={course.section_id} className="course-analytics-card">
                    <div className="course-card-top">
                      <div>
                        <strong>{course.course}</strong>
                        <small>
                          {course.section} · Teacher: {course.teacher_username}
                        </small>
                      </div>
                      <span
                        className={`status-pill ${
                          course.attendance_percentage >= 75 ? "pill-safe" : "pill-danger"
                        }`}
                      >
                        {course.attendance_percentage >= 75 ? "Safe" : "Low"}
                      </span>
                    </div>

                    <div className="course-card-stats">
                      <div className="course-stat-col">
                        <strong>{course.total_lectures}</strong>
                        <span>Conducted</span>
                      </div>
                      <div className="course-stat-col">
                        <strong style={{ color: "#22c55e" }}>{course.attended}</strong>
                        <span>Attended</span>
                      </div>
                      <div className="course-stat-col">
                        <strong style={{ color: "#ef4444" }}>{course.absent}</strong>
                        <span>Absent</span>
                      </div>
                    </div>

                    <div className="course-card-footer">
                      <span>Rate: <b>{course.attendance_percentage}%</b></span>
                      <span>
                        {course.attendance_percentage >= 75 ? (
                          <span className="text-safe">Criteria met</span>
                        ) : (
                          <span className="text-danger">
                            Need +{course.classes_needed_for_75} lectures
                          </span>
                        )}
                      </span>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}

/** Full Campus Analytics Page for Administrator */
export function CampusAnalyticsPage({ students = [], departments = [], overview, onNavigate }) {
  const [teachers, setTeachers] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [selectedTeacher, setSelectedTeacher] = useState(null);
  const [selectedStudent, setSelectedStudent] = useState(null);
  const [activeTab, setActiveTab] = useState("overview"); // "overview" | "teachers" | "students"

  useEffect(() => {
    let active = true;
    api
      .teachersOverview()
      .then((res) => {
        if (active) setTeachers(res);
      })
      .catch((err) => {
        if (active) setError(err.message);
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, []);

  return (
    <section className="campus-analytics-page">
      <div className="timetable-toolbar" style={{ marginBottom: 20 }}>
        <div className="day-filter-tabs">
          <button
            type="button"
            className={activeTab === "overview" ? "active" : ""}
            onClick={() => setActiveTab("overview")}
          >
            Executive Overview
          </button>
          <button
            type="button"
            className={activeTab === "teachers" ? "active" : ""}
            onClick={() => setActiveTab("teachers")}
          >
            Registered Teachers ({teachers.length})
          </button>
          <button
            type="button"
            className={activeTab === "students" ? "active" : ""}
            onClick={() => setActiveTab("students")}
          >
            Student Directory &amp; 75% Analysis ({students.length})
          </button>
        </div>
        <button
          type="button"
          className="secondary-button"
          onClick={() => onNavigate("timetable")}
        >
          View College Timetable →
        </button>
      </div>

      {error && <div className="inline-error">{error}</div>}

      {/* ── OVERVIEW TAB ── */}
      {activeTab === "overview" && (
        <>
          <section className="stat-grid">
            <div className="stat-card">
              <div className="stat-icon">↗</div>
              <div>
                <span>Campus Average Attendance</span>
                <strong>{overview?.average_attendance_percentage ?? 0}%</strong>
              </div>
            </div>
            <div className="stat-card">
              <div className="stat-icon">◌</div>
              <div>
                <span>Total Registered Students</span>
                <strong>{students.length}</strong>
              </div>
            </div>
            <div className="stat-card">
              <div className="stat-icon">✓</div>
              <div>
                <span>Registered Faculty / Teachers</span>
                <strong>{teachers.length}</strong>
              </div>
            </div>
            <div className="stat-card">
              <div className="stat-icon">!</div>
              <div>
                <span>Students Below 75% Criteria</span>
                <strong style={{ color: "#ef4444" }}>
                  {overview?.risk_distribution?.high ?? 0}
                </strong>
              </div>
            </div>
          </section>

          <div className="content-grid" style={{ marginBottom: 24 }}>
            <div className="panel">
              <div className="panel-heading">
                <div>
                  <span className="eyebrow">ATTENDANCE DISTRIBUTION</span>
                  <h3>Risk &amp; Compliance Breakdown</h3>
                </div>
              </div>
              <DonutChart
                size={200}
                strokeWidth={24}
                centerValue={`${overview?.average_attendance_percentage ?? 0}%`}
                centerLabel="Campus Avg"
                data={[
                  {
                    label: "Healthy (≥85%)",
                    value: overview?.risk_distribution?.low ?? 0,
                    color: "#22c55e",
                  },
                  {
                    label: "Medium (75-84%)",
                    value: overview?.risk_distribution?.medium ?? 0,
                    color: "#f59e0b",
                  },
                  {
                    label: "Critical Shortage (<75%)",
                    value: overview?.risk_distribution?.high ?? 0,
                    color: "#ef4444",
                  },
                ]}
              />
            </div>

            <div className="panel">
              <div className="panel-heading">
                <div>
                  <span className="eyebrow">ACADEMIC DEPARTMENTS</span>
                  <h3>Attendance by Department</h3>
                </div>
              </div>
              {departments.length === 0 ? (
                <div className="chart-empty">No department attendance records available.</div>
              ) : (
                <BarChart
                  height={190}
                  unit="%"
                  data={departments.map((d) => ({
                    label: d.department,
                    sublabel: `${d.student_count} students`,
                    value: d.average_attendance_percentage,
                    max: 100,
                  }))}
                />
              )}
            </div>
          </div>
        </>
      )}

      {/* ── TEACHERS TAB ── */}
      {(activeTab === "teachers" || activeTab === "overview") && (
        <section className="panel" style={{ marginBottom: 24 }}>
          <div className="panel-heading">
            <div>
              <span className="eyebrow">FACULTY PERFORMANCE</span>
              <h3>Registered Teachers &amp; Course Attendance Analysis</h3>
              <p>
                Click on any teacher's name to view class-by-class participation and how many students were present out of total registered.
              </p>
            </div>
            <span className="count-badge">{teachers.length} teachers</span>
          </div>

          {loading ? (
            <p role="status">Loading registered teachers…</p>
          ) : teachers.length === 0 ? (
            <div className="empty-state">
              <span>○</span>
              <p>No teachers registered yet.</p>
            </div>
          ) : (
            <div className="table-wrap">
              <table>
                <thead>
                  <tr>
                    <th>Teacher Name / Username</th>
                    <th>Role</th>
                    <th>Assigned Courses</th>
                    <th>Registered Students Enrolled</th>
                    <th>Avg Class Attendance</th>
                    <th>Action</th>
                  </tr>
                </thead>
                <tbody>
                  {teachers.map((teacher) => (
                    <tr
                      key={teacher.username}
                      className="clickable-row"
                      onClick={() => setSelectedTeacher(teacher.username)}
                    >
                      <td>
                        <div className="student-cell">
                          <div className="teacher-avatar">
                            {teacher.username.charAt(0).toUpperCase()}
                          </div>
                          <strong>{teacher.username}</strong>
                        </div>
                      </td>
                      <td>{teacher.role}</td>
                      <td>{teacher.total_courses} course offering(s)</td>
                      <td>
                        <strong>{teacher.total_enrolled_students}</strong> students
                      </td>
                      <td>
                        <span
                          className="present-badge"
                          style={{
                            backgroundColor:
                              teacher.average_attendance_rate >= 75
                                ? "rgba(34,197,94,0.15)"
                                : "rgba(239,68,68,0.15)",
                            color:
                              teacher.average_attendance_rate >= 75
                                ? "#22c55e"
                                : "#ef4444",
                          }}
                        >
                          {teacher.average_attendance_rate}%
                        </span>
                      </td>
                      <td>
                        <button
                          type="button"
                          className="text-button"
                          onClick={(e) => {
                            e.stopPropagation();
                            setSelectedTeacher(teacher.username);
                          }}
                        >
                          View class analysis →
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </section>
      )}

      {/* ── STUDENTS TAB ── */}
      {(activeTab === "students" || activeTab === "overview") && (
        <section className="panel">
          <div className="panel-heading">
            <div>
              <span className="eyebrow">STUDENT DIRECTORY</span>
              <h3>Student Attendance &amp; 75% Criteria Tracker</h3>
              <p>
                Click on any student to inspect how many lectures they need to attend to satisfy the 75% threshold and view per-course charts.
              </p>
            </div>
            <span className="count-badge">{students.length} students</span>
          </div>

          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Student Name</th>
                  <th>Roll Number</th>
                  <th>Department</th>
                  <th>Year</th>
                  <th>Action</th>
                </tr>
              </thead>
              <tbody>
                {students.map((st) => (
                  <tr
                    key={st.id}
                    className="clickable-row"
                    onClick={() => setSelectedStudent(st)}
                  >
                    <td>
                      <div className="student-cell">
                        <div className="avatar">
                          {st.name.charAt(0).toUpperCase()}
                        </div>
                        <strong>{st.name}</strong>
                      </div>
                    </td>
                    <td>{st.roll_no}</td>
                    <td>{st.department}</td>
                    <td>{st.year}</td>
                    <td>
                      <button
                        type="button"
                        className="text-button"
                        onClick={(e) => {
                          e.stopPropagation();
                          setSelectedStudent(st);
                        }}
                      >
                        Inspect 75% criteria &amp; courses →
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>
      )}

      {/* Teacher Analysis Modal */}
      {selectedTeacher && (
        <TeacherDetailModal
          username={selectedTeacher}
          onClose={() => setSelectedTeacher(null)}
        />
      )}

      {/* Student Analysis Modal */}
      {selectedStudent && (
        <StudentDetailModal
          studentId={selectedStudent.id}
          studentName={selectedStudent.name}
          onClose={() => setSelectedStudent(null)}
        />
      )}
    </section>
  );
}

/** College Timetable Page for Admin & Staff */
export function CollegeTimetablePage() {
  const [slots, setSlots] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [courseFilter, setCourseFilter] = useState("");
  const [roomFilter, setRoomFilter] = useState("");

  useEffect(() => {
    let active = true;
    api
      .timetable()
      .then((res) => {
        if (active) setSlots(res);
      })
      .catch((err) => {
        if (active) setError(err.message);
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, []);

  const rooms = Array.from(new Set(slots.map((s) => s.room))).sort();

  return (
    <section className="panel">
      <div className="panel-heading">
        <div>
          <span className="eyebrow">
            G H RAISONI COLLEGE OF ENGINEERING AND MANAGEMENT, WAGHOLI, PUNE
          </span>
          <h3>DEPARTMENT OF ELECTRONICS &amp; TELECOMMUNICATION ENGINEERING</h3>
          <p>
            Final Year BTech E&amp;TC · Semester-VII (Odd SEM) - Winter 2026 · Classrooms: 102A / 102B / 301A
          </p>
        </div>
        <span className="count-badge">{slots.length} Timetable Slots</span>
      </div>

      <div className="report-filters" style={{ margin: "16px 0" }}>
        <label className="field">
          <span>Filter by Course Name</span>
          <input
            value={courseFilter}
            onChange={(e) => setCourseFilter(e.target.value)}
            placeholder="e.g. Mobile, Embedded, VLSI..."
          />
        </label>
        <label className="field">
          <span>Filter by Classroom</span>
          <select value={roomFilter} onChange={(e) => setRoomFilter(e.target.value)}>
            <option value="">All Classrooms</option>
            {rooms.map((r) => (
              <option key={r} value={r}>
                Room {r}
              </option>
            ))}
          </select>
        </label>
        {(courseFilter || roomFilter) && (
          <button
            type="button"
            className="secondary-button"
            onClick={() => {
              setCourseFilter("");
              setRoomFilter("");
            }}
          >
            Clear Filters
          </button>
        )}
      </div>

      {loading ? (
        <p role="status">Loading timetable data…</p>
      ) : error ? (
        <div className="inline-error">{error}</div>
      ) : (
        <CollegeTimetableGrid
          slots={slots}
          filterCourse={courseFilter}
          filterRoom={roomFilter}
        />
      )}

      {/* Timetable Faculty Directory */}
      <div className="panel quick-panel" style={{ marginTop: 24 }}>
        <span className="eyebrow">FACULTY &amp; COURSE COORDINATORS DIRECTORY</span>
        <div
          style={{
            display: "grid",
            gridTemplateColumns: "repeat(auto-fit, minmax(240px, 1fr))",
            gap: 12,
            marginTop: 12,
          }}
        >
          <div className="quick-item">
            <b>NB</b>
            <span>
              <strong>Mr. Nilesh Bhoskar</strong> (Class Teacher) · Mobile Communication &amp; Networks
            </span>
          </div>
          <div className="quick-item">
            <b>KJ</b>
            <span>
              <strong>Dr. Kavita Joshi</strong> · Embedded System Design
            </span>
          </div>
          <div className="quick-item">
            <b>PC</b>
            <span>
              <strong>Dr. Pankajkumar Choudhary</strong> · Analog VLSI Design
            </span>
          </div>
          <div className="quick-item">
            <b>SW</b>
            <span>
              <strong>Dr. Surendra Waghmare</strong> · Automotive Embedded Systems
            </span>
          </div>
          <div className="quick-item">
            <b>AP</b>
            <span>
              <strong>Dr. Atul Prakash</strong> · System on Chip
            </span>
          </div>
          <div className="quick-item">
            <b>RP</b>
            <span>
              <strong>Dr. Rupali Patil</strong> · Data Analytics
            </span>
          </div>
          <div className="quick-item">
            <b>MW</b>
            <span>
              <strong>Dr. Manisha Waje</strong> · Natural Language Processing
            </span>
          </div>
          <div className="quick-item">
            <b>SGH</b>
            <span>
              <strong>Dr. Sudhir Hate</strong> · Deep Learning / Research Methodology
            </span>
          </div>
          <div className="quick-item">
            <b>SL</b>
            <span>
              <strong>Dr. Shubhangi Lohakpur</strong> · Generative AI Systems
            </span>
          </div>
          <div className="quick-item">
            <b>MB</b>
            <span>
              <strong>Dr. Meeta Bakuli</strong> · Java Programming
            </span>
          </div>
          <div className="quick-item">
            <b>SJ</b>
            <span>
              <strong>Ms. Sanchita Jantre</strong> · Web Technology
            </span>
          </div>
          <div className="quick-item">
            <b>DY</b>
            <span>
              <strong>Mrs. Diksha Yedake</strong> · Cloud Computing
            </span>
          </div>
          <div className="quick-item">
            <b>RT</b>
            <span>
              <strong>Dr. Rajashree Thosar</strong> · Software Testing
            </span>
          </div>
        </div>
      </div>
    </section>
  );
}

/** Teacher Analytics Dashboard Component (renders inside Teacher RoleWorkspace) */
export function TeacherAnalyticsDashboard({ teacherAnalytics, username }) {
  const [selectedCourse, setSelectedCourse] = useState(null);

  if (!teacherAnalytics) {
    return (
      <div className="panel">
        <p>Loading course analytics for {username}…</p>
      </div>
    );
  }

  const courses = teacherAnalytics.courses || [];
  const totalEnrolled = courses.reduce((sum, c) => sum + c.enrolled_students, 0);
  const totalSessions = courses.reduce((sum, c) => sum + c.finalized_sessions, 0);
  const activeCourse = selectedCourse || courses[0];

  return (
    <div className="teacher-analytics-space">
      <section className="stat-grid" style={{ marginBottom: 20 }}>
        <div className="stat-card">
          <div className="stat-icon">▤</div>
          <div>
            <span>My Registered Courses</span>
            <strong>{courses.length}</strong>
          </div>
        </div>
        <div className="stat-card">
          <div className="stat-icon">◌</div>
          <div>
            <span>Total Enrolled Students</span>
            <strong>{totalEnrolled}</strong>
          </div>
        </div>
        <div className="stat-card">
          <div className="stat-icon">✓</div>
          <div>
            <span>Conducted Lectures</span>
            <strong>{totalSessions}</strong>
          </div>
        </div>
        <div className="stat-card">
          <div className="stat-icon">↗</div>
          <div>
            <span>Course Overall Rate</span>
            <strong>
              {activeCourse ? `${activeCourse.overall_attendance_rate}%` : "—"}
            </strong>
          </div>
        </div>
      </section>

      {courses.length === 0 ? (
        <div className="empty-state">
          <span>○</span>
          <p>No courses registered to your account yet. Use "My Courses" to create one.</p>
        </div>
      ) : (
        <>
          <div className="day-filter-tabs" style={{ marginBottom: 18 }}>
            {courses.map((c) => (
              <button
                key={c.section_id}
                type="button"
                className={activeCourse?.section_id === c.section_id ? "active" : ""}
                onClick={() => setSelectedCourse(c)}
              >
                {c.course} ({c.section})
              </button>
            ))}
          </div>

          {activeCourse && (
            <div className="panel">
              <div className="panel-heading">
                <div>
                  <span className="eyebrow">
                    ROOM {activeCourse.classroom_id} · {activeCourse.section}
                  </span>
                  <h3>{activeCourse.course} — Attendance Analysis</h3>
                  <p>
                    Showing how many students were present out of the{" "}
                    <strong>{activeCourse.enrolled_students} total students registered</strong> for this class.
                  </p>
                </div>
                <span
                  className="pill"
                  style={{
                    backgroundColor:
                      activeCourse.overall_attendance_rate >= 75
                        ? "rgba(34,197,94,0.15)"
                        : "rgba(239,68,68,0.15)",
                    color:
                      activeCourse.overall_attendance_rate >= 75 ? "#22c55e" : "#ef4444",
                    fontSize: 14,
                    border: "none",
                  }}
                >
                  {activeCourse.overall_attendance_rate}% Rate
                </span>
              </div>

              <h4 style={{ margin: "16px 0 6px", fontSize: 13, color: "var(--muted)" }}>
                STUDENTS PRESENT OUT OF TOTAL REGISTERED ({activeCourse.enrolled_students} REGISTERED)
              </h4>
              <SessionAttendanceChart sessions={activeCourse.session_history} />

              {activeCourse.session_history.length > 0 && (
                <div className="table-wrap" style={{ marginTop: 20 }}>
                  <table>
                    <thead>
                      <tr>
                        <th>Date</th>
                        <th>Started At</th>
                        <th>Present / Registered</th>
                        <th>Turnout %</th>
                        <th>Absences</th>
                      </tr>
                    </thead>
                    <tbody>
                      {activeCourse.session_history.map((s) => (
                        <tr key={s.session_id}>
                          <td>{s.date}</td>
                          <td>{new Date(s.started_at).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })}</td>
                          <td>
                            <strong>
                              {s.present} of {s.expected} present
                            </strong>
                          </td>
                          <td>
                            <span
                              className="present-badge"
                              style={{
                                backgroundColor:
                                  s.rate >= 75
                                    ? "rgba(34,197,94,0.15)"
                                    : "rgba(239,68,68,0.15)",
                                color: s.rate >= 75 ? "#22c55e" : "#ef4444",
                              }}
                            >
                              {s.rate}%
                            </span>
                          </td>
                          <td>{s.absent} absent</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </div>
          )}
        </>
      )}
    </div>
  );
}


/** Student Private Workspace with 75% Rule, Upcoming Lectures & Subject Analytics */
export function StudentWorkspace({ data, username, onLogout }) {
  const [tab, setTab] = useState("overview");
  const analytics = data?.analytics || {};
  const courseAnalytics = data?.course_analytics || [];
  const upcoming = data?.upcoming_lectures || [];
  const todaySchedule = data?.today_schedule || [];
  const records = data?.records || [];

  const studentName = analytics.name || username;

  return (
    <main className="main-content role-workspace">
      <header className="role-header">
        <div>
          <span className="eyebrow">CAMPUSEYE · STUDENT PORTAL</span>
          <h1>My Attendance &amp; Academic Status</h1>
          <p>
            Welcome, <strong>{studentName}</strong> (Roll: {analytics.roll_no || "—"}) ·{" "}
            {analytics.department} · {analytics.year}
          </p>
        </div>
        <div style={{ display: "flex", gap: "10px", alignItems: "center" }}>
          <ThemeSwitcher />
          <button className="secondary-button" onClick={onLogout}>
            Sign out
          </button>
        </div>
      </header>

      {/* Navigation Tabs */}
      <nav className="attendance-mode-tabs" aria-label="Student navigation" style={{ marginBottom: 20 }}>
        {[
          ["overview", "Overview & 75% Rule"],
          ["upcoming", `Upcoming Lectures (${upcoming.length})`],
          ["courses", `Subject Analytics (${courseAnalytics.length})`],
          ["timetable", "College Timetable"],
          ["history", `Attendance History (${records.length})`],
        ].map(([key, label]) => (
          <button
            key={key}
            type="button"
            className={tab === key ? "active" : ""}
            onClick={() => setTab(key)}
          >
            {label}
          </button>
        ))}
      </nav>

      {/* ── TAB 1: OVERVIEW & 75% CRITERIA ── */}
      {tab === "overview" && (
        <section className="student-overview-tab">
          {/* Mandatory 75% Criteria Analyzer */}
          <CriteriaAnalyzer
            attendancePercentage={analytics.attendance_percentage || 0}
            attended={analytics.present_count || 0}
            conducted={analytics.total_records || 0}
            neededFor75={analytics.classes_needed_for_75_percent || 0}
          />

          <section className="stat-grid" style={{ marginBottom: 20 }}>
            <div className="stat-card">
              <div className="stat-icon">↗</div>
              <div>
                <span>Overall Finalized Attendance</span>
                <strong
                  style={{
                    color:
                      analytics.attendance_percentage >= 75 ? "#22c55e" : "#ef4444",
                  }}
                >
                  {analytics.total_records ? `${analytics.attendance_percentage}%` : "—"}
                </strong>
              </div>
            </div>
            <div className="stat-card">
              <div className="stat-icon">▤</div>
              <div>
                <span>Conducted Lectures Total</span>
                <strong>{analytics.total_records || 0}</strong>
              </div>
            </div>
            <div className="stat-card">
              <div className="stat-icon">✓</div>
              <div>
                <span>Attended (Including Late)</span>
                <strong>{analytics.present_count || 0}</strong>
              </div>
            </div>
            <div className="stat-card">
              <div className="stat-icon">!</div>
              <div>
                <span>Recorded Absences</span>
                <strong style={{ color: analytics.absent_count > 3 ? "#ef4444" : "var(--strong)" }}>
                  {analytics.absent_count || 0}
                </strong>
              </div>
            </div>
          </section>

          <div className="content-grid" style={{ marginBottom: 24 }}>
            <div className="panel" style={{ display: "flex", flexDirection: "column", alignItems: "center" }}>
              <span className="eyebrow">ATTENDANCE DISTRIBUTION</span>
              <DonutChart
                size={180}
                strokeWidth={22}
                centerValue={`${analytics.attendance_percentage || 0}%`}
                centerLabel="My Rate"
                data={[
                  {
                    label: "Present",
                    value: (analytics.present_count || 0) - (analytics.late_count || 0),
                    color: "#22c55e",
                  },
                  { label: "Late", value: analytics.late_count || 0, color: "#f59e0b" },
                  { label: "Absent", value: analytics.absent_count || 0, color: "#ef4444" },
                ]}
              />
            </div>

            <div className="panel quick-panel">
              <span className="eyebrow">TODAY'S SCHEDULE</span>
              <h3>Today's Classes</h3>
              {todaySchedule.length === 0 ? (
                <div className="empty-state">
                  <span>○</span>
                  <p>No lectures scheduled for you today.</p>
                </div>
              ) : (
                todaySchedule.map((item, idx) => (
                  <div className="quick-item" key={idx}>
                    <b>{item.start_time}</b>
                    <span>
                      <strong>{item.course}</strong> · Room {item.room} · {item.teacher_name} ({item.status})
                    </span>
                  </div>
                ))
              )}
            </div>
          </div>
        </section>
      )}

      {/* ── TAB 2: UPCOMING LECTURES ── */}
      {tab === "upcoming" && (
        <section className="student-upcoming-tab panel">
          <div className="panel-heading">
            <div>
              <span className="eyebrow">COLLEGE TIMETABLE SYNC</span>
              <h3>Upcoming Lectures &amp; Practical Sessions</h3>
              <p>
                Live schedule for your enrolled courses, referenced directly from the college timetable.
              </p>
            </div>
            <span className="count-badge">{upcoming.length} Upcoming</span>
          </div>

          {upcoming.length === 0 ? (
            <div className="empty-state">
              <span>○</span>
              <p>No upcoming lectures found for your enrolled subjects.</p>
            </div>
          ) : (
            <div className="day-slot-list" style={{ marginTop: 16 }}>
              {upcoming.map((slot, idx) => (
                <div
                  key={idx}
                  className={`slot-card ${slot.is_practical ? "practical-slot" : "theory-slot"}`}
                  style={{ padding: "14px 18px", marginBottom: 12 }}
                >
                  <div className="slot-time-room">
                    <div style={{ display: "flex", gap: 10, alignItems: "center" }}>
                      <span className="pill" style={{ fontSize: 11 }}>
                        {slot.is_today ? "TODAY" : slot.day_name}
                      </span>
                      <span className="slot-time">
                        {slot.start_time} – {slot.end_time}
                      </span>
                    </div>
                    <span className="slot-room-badge" style={{ fontSize: 12, padding: "4px 8px" }}>
                      Classroom {slot.room}
                    </span>
                  </div>

                  <strong className="slot-course" style={{ fontSize: 16, margin: "8px 0" }}>
                    {slot.course}
                  </strong>

                  <div className="slot-footer">
                    <span className="slot-teacher">
                      Faculty: <strong>{slot.teacher_name}</strong> ({slot.teacher_code})
                    </span>
                    {slot.track && <span className="slot-track-pill">{slot.track}</span>}
                    {slot.is_practical ? (
                      <span className="slot-pr-pill">Lab Practical</span>
                    ) : (
                      <span className="slot-track-pill" style={{ background: "rgba(242,138,36,0.15)", color: "#f28a24" }}>
                        Theory Lecture
                      </span>
                    )}
                  </div>
                </div>
              ))}
            </div>
          )}
        </section>
      )}

      {/* ── TAB 3: SUBJECT-WISE ANALYTICS & 75% CRITERIA ── */}
      {tab === "courses" && (
        <section className="student-courses-tab panel">
          <div className="panel-heading">
            <div>
              <span className="eyebrow">ACADEMIC PERFORMANCE</span>
              <h3>Subject-Wise Attendance &amp; 75% Criteria Analysis</h3>
              <p>
                Track your attendance percentage for each enrolled course against the 75% attendance criteria.
              </p>
            </div>
            <span className="count-badge">{courseAnalytics.length} Subjects</span>
          </div>

          {courseAnalytics.length === 0 ? (
            <div className="empty-state">
              <span>○</span>
              <p>No course analytics available yet.</p>
            </div>
          ) : (
            <>
              {/* Visual Bar Chart comparing all subjects against 75% target line */}
              <div style={{ marginTop: 16, marginBottom: 24 }}>
                <h4 style={{ fontSize: 13, color: "var(--muted)", marginBottom: 12 }}>
                  ATTENDANCE RATE PER SUBJECT VS 75% TARGET
                </h4>
                <BarChart
                  height={190}
                  unit="%"
                  data={courseAnalytics.map((c) => ({
                    label: c.course.length > 16 ? c.course.slice(0, 15) + "…" : c.course,
                    sublabel: c.section,
                    value: c.attendance_percentage,
                    max: 100,
                    details: `${c.attended}/${c.total_lectures} classes attended`,
                  }))}
                />
              </div>

              <div className="course-analytics-grid">
                {courseAnalytics.map((c) => (
                  <div key={c.section_id} className="course-analytics-card">
                    <div className="course-card-top">
                      <div>
                        <strong>{c.course}</strong>
                        <small>
                          {c.section} · Prof. {c.teacher_username}
                        </small>
                      </div>
                      <ProgressRing
                        size={75}
                        strokeWidth={7}
                        percentage={c.attendance_percentage}
                        label=""
                      />
                    </div>

                    <div className="course-card-stats">
                      <div className="course-stat-col">
                        <strong>{c.total_lectures}</strong>
                        <span>Conducted</span>
                      </div>
                      <div className="course-stat-col">
                        <strong style={{ color: "#22c55e" }}>{c.attended}</strong>
                        <span>Attended</span>
                      </div>
                      <div className="course-stat-col">
                        <strong style={{ color: "#ef4444" }}>{c.absent}</strong>
                        <span>Absent</span>
                      </div>
                    </div>

                    <div className="course-card-footer">
                      <span>Standing: <b>{c.attendance_percentage}%</b></span>
                      {c.attendance_percentage >= 75 ? (
                        <span className="text-safe" style={{ fontWeight: 700 }}>
                          ✓ Criteria Met
                        </span>
                      ) : (
                        <span className="text-danger" style={{ fontWeight: 700 }}>
                          Attend next {c.classes_needed_for_75} lectures
                        </span>
                      )}
                    </div>
                  </div>
                ))}
              </div>
            </>
          )}
        </section>
      )}

      {/* ── TAB 4: COLLEGE TIMETABLE ── */}
      {tab === "timetable" && (
        <CollegeTimetablePage />
      )}

      {/* ── TAB 5: ATTENDANCE HISTORY ── */}
      {tab === "history" && (
        <section className="panel">
          <div className="panel-heading">
            <div>
              <span className="eyebrow">ATTENDANCE LOG</span>
              <h3>Recorded Class Sessions</h3>
              <p>Official verified records from completed classroom sessions.</p>
            </div>
            <span className="count-badge">{records.length} Records</span>
          </div>

          {!records.length ? (
            <div className="empty-state">
              <span>○</span>
              <p>No attendance records logged yet.</p>
            </div>
          ) : (
            <div className="table-wrap">
              <table>
                <thead>
                  <tr>
                    <th>Date</th>
                    <th>Class Session</th>
                    <th>Status</th>
                    <th>Finalized</th>
                  </tr>
                </thead>
                <tbody>
                  {records.map((row, idx) => (
                    <tr key={idx}>
                      <td>{row.date}</td>
                      <td>{row.session_id ? `Lecture Session #${row.session_id}` : "Camera Capture"}</td>
                      <td>
                        <span
                          className="present-badge"
                          style={{
                            backgroundColor:
                              row.status === "present"
                                ? "rgba(34,197,94,0.15)"
                                : row.status === "late"
                                ? "rgba(245,158,11,0.15)"
                                : "rgba(239,68,68,0.15)",
                            color:
                              row.status === "present"
                                ? "#22c55e"
                                : row.status === "late"
                                ? "#f59e0b"
                                : "#ef4444",
                          }}
                        >
                          {row.status}
                        </span>
                      </td>
                      <td>{row.reviewed ? "Finalized" : "Pending review"}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </section>
      )}
    </main>
  );
}

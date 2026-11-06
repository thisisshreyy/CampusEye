import React, { useState } from "react";

/** Donut / Pie chart with interactive legend and center label */
export function DonutChart({
  data = [], // [{ label, value, color }]
  size = 180,
  strokeWidth = 24,
  centerValue = "",
  centerLabel = "",
}) {
  const [hovered, setHovered] = useState(null);
  const total = data.reduce((sum, item) => sum + (item.value || 0), 0);
  const radius = (size - strokeWidth) / 2;
  const circumference = 2 * Math.PI * radius;

  let currentOffset = 0;
  const slices = data.map((item, index) => {
    const fraction = total > 0 ? item.value / total : 0;
    const strokeDasharray = `${fraction * circumference} ${circumference}`;
    const strokeDashoffset = -currentOffset;
    currentOffset += fraction * circumference;
    return {
      ...item,
      strokeDasharray,
      strokeDashoffset,
      percent: Math.round(fraction * 100),
      index,
    };
  });

  return (
    <div className="chart-container donut-chart-container">
      <div className="donut-svg-wrap" style={{ width: size, height: size }}>
        <svg width={size} height={size} viewBox={`0 0 ${size} ${size}`}>
          {/* Background ring */}
          <circle
            cx={size / 2}
            cy={size / 2}
            r={radius}
            fill="none"
            stroke="rgba(255,255,255,0.06)"
            strokeWidth={strokeWidth}
          />
          {total > 0 &&
            slices.map((slice) => (
              <circle
                key={slice.label}
                cx={size / 2}
                cy={size / 2}
                r={radius}
                fill="none"
                stroke={slice.color}
                strokeWidth={hovered === slice.index ? strokeWidth + 4 : strokeWidth}
                strokeDasharray={slice.strokeDasharray}
                strokeDashoffset={slice.strokeDashoffset}
                strokeLinecap="round"
                transform={`rotate(-90 ${size / 2} ${size / 2})`}
                style={{
                  transition: "all 0.3s ease",
                  cursor: "pointer",
                  opacity: hovered !== null && hovered !== slice.index ? 0.45 : 1,
                }}
                onMouseEnter={() => setHovered(slice.index)}
                onMouseLeave={() => setHovered(null)}
              />
            ))}
        </svg>
        <div className="donut-center-label">
          <strong>
            {hovered !== null
              ? `${slices[hovered]?.value} (${slices[hovered]?.percent}%)`
              : centerValue || (total > 0 ? total : "0")}
          </strong>
          <span>{hovered !== null ? slices[hovered]?.label : centerLabel || "Total"}</span>
        </div>
      </div>
      <div className="chart-legend">
        {slices.map((slice) => (
          <div
            key={slice.label}
            className={`legend-item ${hovered === slice.index ? "highlighted" : ""}`}
            onMouseEnter={() => setHovered(slice.index)}
            onMouseLeave={() => setHovered(null)}
          >
            <span className="legend-dot" style={{ backgroundColor: slice.color }} />
            <span className="legend-text">
              <strong>{slice.label}</strong>: {slice.value} ({slice.percent}%)
            </span>
          </div>
        ))}
      </div>
    </div>
  );
}

/** Grouped or single bar chart for class sessions or course attendance */
export function BarChart({
  data = [], // [{ label, value, max, sublabel, color }]
  height = 180,
  barWidth = 28,
  unit = "%",
}) {
  const [hovered, setHovered] = useState(null);
  if (!data.length) {
    return <div className="chart-empty">No data to display</div>;
  }

  const maxValue = Math.max(...data.map((d) => d.max || d.value || 100), 10);

  return (
    <div className="chart-container bar-chart-container">
      <div className="bar-chart-body" style={{ height }}>
        {/* Horizontal reference grid lines */}
        <div className="grid-line" style={{ bottom: "75%" }}>
          <span className="grid-label">75{unit} (Target)</span>
        </div>
        <div className="grid-line" style={{ bottom: "50%" }}>
          <span className="grid-label">50{unit}</span>
        </div>
        <div className="grid-line" style={{ bottom: "25%" }}>
          <span className="grid-label">25{unit}</span>
        </div>

        <div className="bars-track">
          {data.map((item, index) => {
            const pct = Math.min(100, Math.round((item.value / maxValue) * 100));
            const barColor =
              item.color ||
              (item.value >= 75
                ? "#22c55e"
                : item.value >= 60
                ? "#f59e0b"
                : "#ef4444");

            return (
              <div
                key={index}
                className="bar-column"
                onMouseEnter={() => setHovered(index)}
                onMouseLeave={() => setHovered(null)}
              >
                <div className="bar-fill-wrap">
                  <div
                    className="bar-fill"
                    style={{
                      height: `${pct}%`,
                      backgroundColor: barColor,
                      width: barWidth,
                    }}
                  >
                    <span className="bar-value-bubble">
                      {item.value}
                      {unit}
                    </span>
                  </div>
                </div>
                <div className="bar-label-wrap">
                  <strong className="bar-label">{item.label}</strong>
                  {item.sublabel && <small className="bar-sublabel">{item.sublabel}</small>}
                </div>
              </div>
            );
          })}
        </div>
      </div>
      {hovered !== null && data[hovered] && (
        <div className="chart-tooltip">
          <strong>{data[hovered].label}</strong>
          {data[hovered].sublabel && <span> · {data[hovered].sublabel}</span>}
          <div>
            Score: <b>{data[hovered].value}{unit}</b>
            {data[hovered].details && <span> ({data[hovered].details})</span>}
          </div>
        </div>
      )}
    </div>
  );
}

/** Present vs Registered comparison bar chart for teachers/admins */
export function SessionAttendanceChart({ sessions = [] }) {
  if (!sessions.length) {
    return <div className="chart-empty">No conducted sessions recorded yet.</div>;
  }

  const maxStudents = Math.max(...sessions.map((s) => s.expected || s.present || 1), 5);

  return (
    <div className="session-attendance-chart">
      <div className="session-bars-scroll">
        <div className="session-bars-row">
          {sessions.map((session, idx) => {
            const expected = session.expected || 0;
            const present = session.present || 0;
            const absent = session.absent || Math.max(0, expected - present);
            const rate = session.rate !== undefined ? session.rate : (expected > 0 ? Math.round((present / expected) * 100) : 0);

            const expectedHeight = (expected / maxStudents) * 130;
            const presentHeight = (present / maxStudents) * 130;

            return (
              <div key={session.session_id || idx} className="session-column">
                <div className="session-bars-pair" style={{ height: 130 }}>
                  {/* Total / Registered background pillar */}
                  <div
                    className="pillar pillar-expected"
                    style={{ height: `${expectedHeight}px` }}
                    title={`Registered / Expected: ${expected}`}
                  />
                  {/* Present foreground pillar */}
                  <div
                    className="pillar pillar-present"
                    style={{
                      height: `${presentHeight}px`,
                      backgroundColor: rate >= 75 ? "#22c55e" : rate >= 50 ? "#f59e0b" : "#ef4444",
                    }}
                    title={`Present: ${present} / ${expected} (${rate}%)`}
                  >
                    <span className="pillar-num">{present}</span>
                  </div>
                </div>
                <div className="session-meta">
                  <span className="session-rate-badge" style={{ color: rate >= 75 ? "#22c55e" : "#ef4444" }}>
                    {rate}%
                  </span>
                  <small className="session-date">{session.date ? session.date.slice(5) : `#${idx + 1}`}</small>
                  <small className="session-count-sub">
                    {present}/{expected}
                  </small>
                </div>
              </div>
            );
          })}
        </div>
      </div>
      <div className="session-chart-legend">
        <span><i style={{ background: "#22c55e" }} /> Present students</span>
        <span><i style={{ background: "rgba(255,255,255,0.15)" }} /> Total registered for class</span>
      </div>
    </div>
  );
}

/** Circular progress gauge for single student attendance percentage */
export function ProgressRing({ percentage = 0, size = 110, strokeWidth = 10, label = "Attendance" }) {
  const radius = (size - strokeWidth) / 2;
  const circumference = 2 * Math.PI * radius;
  const offset = circumference - (Math.min(100, Math.max(0, percentage)) / 100) * circumference;

  const color =
    percentage >= 75
      ? "#22c55e" // Safe
      : percentage >= 65
      ? "#f59e0b" // Warning
      : "#ef4444"; // Danger

  return (
    <div className="progress-ring-card">
      <div className="progress-ring-svg" style={{ width: size, height: size }}>
        <svg width={size} height={size}>
          <circle
            cx={size / 2}
            cy={size / 2}
            r={radius}
            fill="transparent"
            stroke="rgba(255, 255, 255, 0.08)"
            strokeWidth={strokeWidth}
          />
          <circle
            cx={size / 2}
            cy={size / 2}
            r={radius}
            fill="transparent"
            stroke={color}
            strokeWidth={strokeWidth}
            strokeDasharray={circumference}
            strokeDashoffset={offset}
            strokeLinecap="round"
            transform={`rotate(-90 ${size / 2} ${size / 2})`}
            style={{ transition: "stroke-dashoffset 0.6s ease" }}
          />
        </svg>
        <div className="progress-ring-text">
          <strong style={{ color }}>{percentage}%</strong>
          <small>{percentage >= 75 ? "Safe" : "Low"}</small>
        </div>
      </div>
      {label && <span className="progress-ring-label">{label}</span>}
    </div>
  );
}

/** 75% Criteria Analyzer Card with dynamic guidance */
export function CriteriaAnalyzer({ attendancePercentage = 0, attended = 0, conducted = 0, neededFor75 = 0 }) {
  const isSafe = attendancePercentage >= 75;
  // If safe, how many classes can student miss before falling below 75%?
  // (attended) / (conducted + m) >= 0.75  =>  m <= (attended / 0.75) - conducted
  const canMiss = isSafe && conducted > 0
    ? Math.max(0, Math.floor(attended / 0.75 - conducted))
    : 0;

  return (
    <div className={`criteria-card ${isSafe ? "criteria-safe" : "criteria-risk"}`}>
      <div className="criteria-header">
        <div>
          <span className="eyebrow">ATTENDANCE CRITERIA ANALYSIS</span>
          <h4>75% Mandatory Attendance Rule</h4>
        </div>
        <span className={`status-pill ${isSafe ? "pill-safe" : "pill-danger"}`}>
          {isSafe ? "Criteria Met" : "Shortage Warning"}
        </span>
      </div>

      <div className="criteria-metric-grid">
        <div className="criteria-metric">
          <span>Current Standing</span>
          <strong style={{ color: isSafe ? "#22c55e" : "#ef4444" }}>{attendancePercentage}%</strong>
          <small>{attended} of {conducted} conducted lectures attended</small>
        </div>
        <div className="criteria-metric">
          <span>Target Threshold</span>
          <strong>75.0%</strong>
          <small>Required by university rules</small>
        </div>
        <div className="criteria-metric highlight">
          <span>Action Required</span>
          {!isSafe ? (
            <>
              <strong className="text-danger">Attend next {neededFor75} classes</strong>
              <small>Without missing any to reach 75%</small>
            </>
          ) : (
            <>
              <strong className="text-safe">Safe Buffer ({canMiss} classes)</strong>
              <small>Can miss up to {canMiss} lecture(s) safely</small>
            </>
          )}
        </div>
      </div>

      <div className="criteria-progress-bar">
        <div
          className="criteria-bar-fill"
          style={{
            width: `${Math.min(100, attendancePercentage)}%`,
            backgroundColor: isSafe ? "#22c55e" : "#ef4444",
          }}
        />
        <div className="criteria-target-mark" style={{ left: "75%" }}>
          <span>75%</span>
        </div>
      </div>
    </div>
  );
}

/** Interactive visual college timetable corresponding to the uploaded timetable */
export function CollegeTimetableGrid({ slots = [], filterCourse = "", filterRoom = "" }) {
  const [selectedDay, setSelectedDay] = useState(null); // null = all days

  const days = [
    { id: 0, name: "Monday" },
    { id: 1, name: "Tuesday" },
    { id: 2, name: "Wednesday" },
    { id: 3, name: "Thursday" },
    { id: 4, name: "Friday" },
  ];

  const periods = [
    { num: 1, time: "09:15 - 10:15", start: "09:15", end: "10:15" },
    { num: 2, time: "10:15 - 11:15", start: "10:15", end: "11:15" },
    { break: true, label: "Short Break (11:15 - 11:30)" },
    { num: 3, time: "11:30 - 12:30", start: "11:30", end: "12:30" },
    { num: 4, time: "12:30 - 01:30", start: "12:30", end: "13:30" },
    { break: true, label: "Lunch Break (01:30 - 02:15)" },
    { num: 5, time: "02:15 - 03:15", start: "14:15", end: "15:15" },
    { num: 6, time: "03:15 - 04:15", start: "15:15", end: "16:15" },
  ];

  const filteredSlots = slots.filter((slot) => {
    if (filterCourse && !slot.course.toLowerCase().includes(filterCourse.toLowerCase())) return false;
    if (filterRoom && slot.room !== filterRoom) return false;
    if (selectedDay !== null && slot.weekday !== selectedDay) return false;
    return true;
  });

  return (
    <div className="college-timetable-widget">
      <div className="timetable-toolbar">
        <div className="day-filter-tabs">
          <button
            type="button"
            className={selectedDay === null ? "active" : ""}
            onClick={() => setSelectedDay(null)}
          >
            All Week
          </button>
          {days.map((d) => (
            <button
              key={d.id}
              type="button"
              className={selectedDay === d.id ? "active" : ""}
              onClick={() => setSelectedDay(d.id)}
            >
              {d.name}
            </button>
          ))}
        </div>
        <span className="timetable-info-tag">Final Year BTech E&TC · Winter 2026</span>
      </div>

      <div className="timetable-cards-grid">
        {days
          .filter((d) => selectedDay === null || selectedDay === d.id)
          .map((d) => {
            const daySlots = filteredSlots.filter((s) => s.weekday === d.id);
            return (
              <div key={d.id} className="day-schedule-card">
                <div className="day-schedule-header">
                  <strong>{d.name}</strong>
                  <span>{daySlots.length} lecture/lab slots</span>
                </div>
                {daySlots.length === 0 ? (
                  <div className="day-empty">No lectures scheduled (Project / Activities)</div>
                ) : (
                  <div className="day-slot-list">
                    {daySlots.map((slot, sIdx) => (
                      <div
                        key={sIdx}
                        className={`slot-card ${slot.is_practical ? "practical-slot" : "theory-slot"}`}
                      >
                        <div className="slot-time-room">
                          <span className="slot-time">
                            {slot.start_time} - {slot.end_time}
                          </span>
                          <span className="slot-room-badge">Room {slot.room}</span>
                        </div>
                        <strong className="slot-course">{slot.course}</strong>
                        <div className="slot-footer">
                          <span className="slot-teacher">
                            {slot.teacher_name} ({slot.teacher_code})
                          </span>
                          {slot.track && <span className="slot-track-pill">{slot.track}</span>}
                          {slot.is_practical && <span className="slot-pr-pill">Practical</span>}
                        </div>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            );
          })}
      </div>
    </div>
  );
}

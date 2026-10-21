from __future__ import annotations

from collections import Counter
from datetime import date, timedelta

from backend.core.time import today_local

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from backend.models import Attendance, Student, ClassSession


def _attendance_dates(records: list[Attendance]) -> set[date]:
    return {record.attendance_date for record in records if record.status.lower() == "present"}


def _current_streak(dates: set[date], today: date) -> int:
    streak = 0
    cursor = today
    while cursor in dates:
        streak += 1
        cursor -= timedelta(days=1)
    return streak


def _absence_streak(dates: set[date], today: date) -> int:
    streak = 0
    cursor = today
    while cursor not in dates:
        streak += 1
        if streak >= 365:
            break
        cursor -= timedelta(days=1)
    return streak


def _risk(attendance_pct: float) -> str:
    if attendance_pct >= 85:
        return "low"
    if attendance_pct >= 75:
        return "medium"
    return "high"


def _required_classes(present: int, total: int, target: float) -> int:
    if total == 0 or present / total >= target:
        return 0
    # (present+n)/(total+n) >= target
    n = int((target * total - present) / (1 - target))
    while (present + n) / (total + n) < target:
        n += 1
    return n


def _build_insights(
    percentage: float,
    recent_percentage: float,
    absent_days: int,
    late_count: int,
    current_streak: int,
    total: int,
) -> list[str]:
    insights: list[str] = []

    if total == 0:
        return ["No attendance history is available yet."]

    if percentage < 75:
        insights.append("Attendance is below the configured 75% risk threshold.")
    elif percentage < 85:
        insights.append("Attendance is acceptable but should be monitored closely.")
    else:
        insights.append("Attendance is currently in the healthy range.")

    if total >= 5 and recent_percentage + 5 < percentage:
        insights.append("Recent attendance is trending downward compared with the full history.")
    elif total >= 5 and recent_percentage > percentage + 5:
        insights.append("Recent attendance is improving compared with the full history.")

    if absent_days >= 3:
        insights.append(f"There are {absent_days} recorded absences in the analyzed period.")

    if late_count:
        insights.append(f"{late_count} attendance record(s) are marked as late.")

    if current_streak >= 3:
        insights.append(f"The student currently has a {current_streak}-lecture attendance streak.")

    return insights


def get_student_analytics(db: Session, student_id: int) -> dict:
    student = db.get(Student, student_id)
    if student is None:
        raise ValueError("Student not found")

    records = list(
        db.scalars(
            select(Attendance)
            .where(Attendance.student_id == student_id)
            .order_by(Attendance.attendance_date.asc(), Attendance.session_id.asc(), Attendance.id.asc())
        ).all()
    )

    # Only finalized lectures contribute to academic percentages. Demo/day marks,
    # unresolved lectures, and excused students do not inflate the denominator.
    reviewed_ids = set(db.scalars(select(ClassSession.id).where(ClassSession.status.in_(["completed", "reviewed"]))))
    records = [row for row in records if row.session_id in reviewed_ids and row.status in {"present", "absent", "late"}]
    total = len(records)
    present = sum(1 for r in records if r.status.lower() in {"present", "late"})
    absent = sum(r.status == "absent" for r in records)
    late = sum(1 for r in records if r.status.lower() == "late")
    percentage = round((present / total) * 100, 2) if total else 0.0

    recent = records[-10:]
    recent_present = sum(1 for r in recent if r.status.lower() in {"present", "late"})
    recent_percentage = round((recent_present / len(recent)) * 100, 2) if recent else 0.0

    current_streak = 0
    absence_streak = 0
    for record in reversed(records):
        if record.status not in {"present", "late"}:
            break
        current_streak += 1
    for record in reversed(records):
        if record.status != "absent":
            break
        absence_streak += 1

    target_75 = _required_classes(present, total, 0.75)
    target_80 = _required_classes(present, total, 0.80)
    target_85 = _required_classes(present, total, 0.85)

    weekday_counts = Counter(
        r.attendance_date.strftime("%A")
        for r in records
        if r.status.lower() == "absent"
    )
    common_absence_day = weekday_counts.most_common(1)[0][0] if weekday_counts else None

    insights = _build_insights(
        percentage, recent_percentage, absent, late, current_streak, total
    )

    return {
        "student_id": student.id,
        "roll_no": student.roll_no,
        "name": student.name,
        "department": student.department,
        "year": student.year,
        "attendance_percentage": percentage,
        "risk_level": _risk(percentage) if total else "unavailable",
        "basis": "finalized lectures; excused and pending excluded",
        "total_records": total,
        "present_count": present,
        "absent_count": absent,
        "late_count": late,
        "recent_attendance_percentage": recent_percentage,
        "current_attendance_streak": current_streak,
        "current_absence_streak": absence_streak,
        "common_absence_weekday": common_absence_day,
        "classes_needed_for_75_percent": target_75,
        "classes_needed_for_80_percent": target_80,
        "classes_needed_for_85_percent": target_85,
        "insights": insights,
    }


def get_overview_analytics(db: Session) -> dict:
    students = list(db.scalars(select(Student)).all())
    records = list(db.scalars(select(Attendance)).all())

    student_analytics = [get_student_analytics(db, student.id) for student in students]
    percentages = [item["attendance_percentage"] for item in student_analytics if item["total_records"]]
    risk_counts = Counter(item["risk_level"] for item in student_analytics)

    today = today_local()
    today_present = len({
        record.student_id for record in records
        if record.attendance_date == today and record.status.lower() == "present"
    })

    return {
        "generated_for": today.isoformat(),
        "student_count": len(students),
        "attendance_record_count": len(records),
        "average_attendance_percentage": round(sum(percentages) / len(percentages), 2) if percentages else 0.0,
        "present_today": today_present,
        "risk_distribution": {
            "low": risk_counts.get("low", 0),
            "medium": risk_counts.get("medium", 0),
            "high": risk_counts.get("high", 0),
            "unavailable": risk_counts.get("unavailable", 0),
        },
        "students_at_high_risk": [
            item for item in student_analytics if item["risk_level"] == "high"
        ],
        "students_needing_attention": [
            item for item in student_analytics if item["risk_level"] in {"medium", "high"}
        ],
    }


def get_department_analytics(db: Session) -> list[dict]:
    students = list(db.scalars(select(Student)).all())
    grouped: dict[str, list[dict]] = {}

    for student in students:
        item = get_student_analytics(db, student.id)
        grouped.setdefault(student.department, []).append(item)

    result = []
    for department, items in sorted(grouped.items()):
        percentages = [item["attendance_percentage"] for item in items if item["total_records"]]
        result.append({
            "department": department,
            "student_count": len(items),
            # A newly enrolled department has no finalized lectures yet. Keep
            # its students visible without dividing by an empty history count.
            "average_attendance_percentage": round(sum(percentages) / len(percentages), 2) if percentages else 0.0,
            "high_risk_students": sum(item["risk_level"] == "high" for item in items),
            "medium_risk_students": sum(item["risk_level"] == "medium" for item in items),
            "low_risk_students": sum(item["risk_level"] == "low" for item in items),
        })
    return result


def get_classroom_analytics(db: Session, classroom_id: int) -> dict:
    from backend.models import ClassSession

    sessions = list(db.scalars(
        select(ClassSession)
        .where(ClassSession.classroom_id == classroom_id)
        .order_by(ClassSession.started_at.desc())
    ).all())
    session_ids = [item.id for item in sessions if item.status in {"completed", "reviewed"}]
    records = list(db.scalars(
        select(Attendance).where(Attendance.session_id.in_(session_ids))
    ).all()) if session_ids else []
    present = sum(1 for record in records if record.status.lower() == "present")
    absent = sum(1 for record in records if record.status.lower() == "absent")
    return {
        "classroom_id": classroom_id,
        "session_count": len(sessions),
        "completed_sessions": sum(item.status in {"completed", "reviewed"} for item in sessions),
        "running_sessions": sum(item.status == "running" for item in sessions),
        "present_records": present,
        "absent_records": absent,
        "attendance_rate": round(100 * present / (present + absent), 2) if present + absent else 0.0,
        "latest_session_id": sessions[0].id if sessions else None,
    }


def get_session_analytics(db: Session, session_id: int) -> dict:
    from backend.models import ClassSession, SessionParticipant

    session = db.get(ClassSession, session_id)
    if session is None:
        raise ValueError("Session not found")
    expected = db.scalar(
        select(func.count(SessionParticipant.id))
        .where(SessionParticipant.session_id == session_id)
    ) or 0
    records = list(db.scalars(select(Attendance).where(Attendance.session_id == session_id)).all())
    present = sum(1 for record in records if record.status.lower() == "present")
    absent = sum(1 for record in records if record.status.lower() == "absent")
    return {
        "session_id": session.id,
        "classroom_id": session.classroom_id,
        "status": session.status,
        "started_at": session.started_at,
        "ended_at": session.ended_at,
        "expected_students": int(expected),
        "present": present,
        "absent": absent,
        "attendance_rate": round(100 * present / expected, 2) if expected else 0.0,
    }

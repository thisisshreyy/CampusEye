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


def get_student_course_analytics(db: Session, student_id: int) -> list[dict]:
    """Per-course attendance breakdown for the student portal analytics."""
    from backend.models.academic import CourseSection, SectionEnrollment

    student = db.get(Student, student_id)
    if student is None:
        raise ValueError("Student not found")

    enrolled_sections = list(db.execute(
        select(CourseSection, SectionEnrollment)
        .join(SectionEnrollment, SectionEnrollment.section_id == CourseSection.id)
        .where(SectionEnrollment.student_id == student_id)
    ).all())

    reviewed_ids = set(db.scalars(
        select(ClassSession.id).where(ClassSession.status.in_(["completed", "reviewed"]))
    ))

    course_analytics = []
    for section, _ in enrolled_sections:
        # Sessions for this course section
        session_ids = set(db.scalars(
            select(ClassSession.id).where(
                ClassSession.section_id == section.id,
                ClassSession.id.in_(reviewed_ids)
            )
        ))
        if not session_ids:
            course_analytics.append({
                "course": section.course,
                "section": section.section,
                "section_id": section.id,
                "teacher_username": section.teacher_username,
                "total_lectures": 0,
                "attended": 0,
                "absent": 0,
                "late": 0,
                "attendance_percentage": 0.0,
                "classes_needed_for_75": 0,
                "status": "no_data",
            })
            continue

        records = list(db.scalars(
            select(Attendance).where(
                Attendance.student_id == student_id,
                Attendance.session_id.in_(session_ids),
                Attendance.status.in_(["present", "absent", "late"]),
            )
        ).all())

        total = len(records)
        attended = sum(1 for r in records if r.status in {"present", "late"})
        absent = sum(1 for r in records if r.status == "absent")
        late = sum(1 for r in records if r.status == "late")
        pct = round(100 * attended / total, 2) if total else 0.0
        needed = _required_classes(attended, total, 0.75)

        status = "safe" if pct >= 75 else ("warning" if pct >= 65 else "danger")
        course_analytics.append({
            "course": section.course,
            "section": section.section,
            "section_id": section.id,
            "teacher_username": section.teacher_username,
            "total_lectures": total,
            "attended": attended,
            "absent": absent,
            "late": late,
            "attendance_percentage": pct,
            "classes_needed_for_75": needed,
            "status": status,
        })

    return course_analytics


def get_teacher_analytics(db: Session, username: str) -> dict:
    """Analytics for a teacher: per-course attendance data with session history."""
    from backend.models.academic import CourseSection, SectionEnrollment
    from backend.models import SessionParticipant

    sections = list(db.scalars(
        select(CourseSection).where(CourseSection.teacher_username == username)
    ).all())

    reviewed_ids = set(db.scalars(
        select(ClassSession.id).where(ClassSession.status.in_(["completed", "reviewed"]))
    ))

    course_data = []
    for section in sections:
        enrolled_count = db.scalar(
            select(func.count(SectionEnrollment.id))
            .where(SectionEnrollment.section_id == section.id)
        ) or 0

        session_list = list(db.scalars(
            select(ClassSession).where(
                ClassSession.section_id == section.id
            ).order_by(ClassSession.started_at.desc())
        ).all())

        session_analytics = []
        total_present_all = 0
        total_absent_all = 0
        finalized_sessions = 0

        for sess in session_list:
            if sess.id not in reviewed_ids:
                continue
            finalized_sessions += 1
            expected = db.scalar(
                select(func.count(SessionParticipant.id))
                .where(SessionParticipant.session_id == sess.id)
            ) or 0
            records = list(db.scalars(
                select(Attendance).where(Attendance.session_id == sess.id)
            ).all())
            p = sum(1 for r in records if r.status in {"present", "late"})
            a = sum(1 for r in records if r.status == "absent")
            total_present_all += p
            total_absent_all += a
            session_analytics.append({
                "session_id": sess.id,
                "date": sess.started_at.strftime("%Y-%m-%d"),
                "started_at": sess.started_at.isoformat(),
                "expected": int(expected),
                "present": p,
                "absent": a,
                "rate": round(100 * p / expected, 2) if expected else 0.0,
            })

        total_all = total_present_all + total_absent_all
        course_data.append({
            "section_id": section.id,
            "course": section.course,
            "section": section.section,
            "classroom_id": section.classroom_id,
            "enrolled_students": enrolled_count,
            "total_sessions": len(session_list),
            "finalized_sessions": finalized_sessions,
            "overall_attendance_rate": round(100 * total_present_all / total_all, 2) if total_all else 0.0,
            "session_history": session_analytics[-20:],  # last 20 sessions
        })

    return {
        "teacher_username": username,
        "courses": course_data,
        "total_courses": len(sections),
    }


def get_admin_teacher_overview(db: Session) -> list[dict]:
    """Overview of all teachers with aggregate course performance."""
    from backend.models.academic import CourseSection, UserAccount

    teachers = list(db.scalars(
        select(UserAccount).where(
            UserAccount.role.in_(["teacher", "admin"]),
            UserAccount.status == "active"
        )
    ).all())

    result = []
    for teacher in teachers:
        analytics = get_teacher_analytics(db, teacher.username)
        total_enrolled = sum(c["enrolled_students"] for c in analytics["courses"])
        avg_rate = 0.0
        rates = [c["overall_attendance_rate"] for c in analytics["courses"] if c["finalized_sessions"] > 0]
        if rates:
            avg_rate = round(sum(rates) / len(rates), 2)

        result.append({
            "username": teacher.username,
            "role": teacher.role,
            "total_courses": analytics["total_courses"],
            "total_enrolled_students": total_enrolled,
            "average_attendance_rate": avg_rate,
            "courses": [
                {
                    "course": c["course"],
                    "section": c["section"],
                    "enrolled_students": c["enrolled_students"],
                    "finalized_sessions": c["finalized_sessions"],
                    "overall_attendance_rate": c["overall_attendance_rate"],
                }
                for c in analytics["courses"]
            ],
        })

    return result


def get_admin_student_detail(db: Session, student_id: int) -> dict:
    """Combined student analytics with per-course breakdown for admin drill-down."""
    overall = get_student_analytics(db, student_id)
    course_breakdown = get_student_course_analytics(db, student_id)
    return {
        **overall,
        "course_breakdown": course_breakdown,
    }

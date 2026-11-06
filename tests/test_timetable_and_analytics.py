"""Tests for timetable slot seeding, upcoming lectures, 75% criteria calculation, and teacher/admin analytics."""

import pytest
from backend.core.database import SessionLocal
from backend.models.timetable import TimetableSlot
from backend.models.student import Student
from backend.models.academic import CourseSection, SectionEnrollment, UserAccount
from backend.services.timetable_service import get_upcoming_lectures, get_full_timetable, get_today_schedule
from backend.services.analytics_service import (
    get_student_analytics,
    get_student_course_analytics,
    get_teacher_analytics,
    get_admin_teacher_overview,
    get_admin_student_detail,
    _required_classes,
)


@pytest.fixture
def db():
    session = SessionLocal()
    try:
        yield session
    finally:
        session.rollback()
        session.close()


def test_timetable_slots_exist(db):
    """Verify college timetable slots were seeded from the uploaded timetable image."""
    slots = get_full_timetable(db)
    assert len(slots) > 0

    # Verify key courses from the image exist
    courses = {s["course"] for s in slots}
    assert "Mobile Communication and Networks" in courses
    assert "Research Methodology" in courses
    assert "Embedded System Design" in courses
    assert "Deep Learning" in courses
    assert "Analog VLSI Design" in courses
    assert "Generative AI Systems" in courses

    # Verify rooms from timetable header: 102A, 102B, 301A, etc.
    rooms = {s["room"] for s in slots}
    assert "102A" in rooms
    assert "102B" in rooms
    assert "301A" in rooms

    # Verify faculty codes from timetable footer: NB, SGH, KJ, etc.
    faculty_codes = {s["teacher_code"] for s in slots}
    assert "NB" in faculty_codes
    assert "SGH" in faculty_codes
    assert "KJ" in faculty_codes


def test_criteria_required_classes_math():
    """Verify 75% criteria formula: (present + n) / (total + n) >= target."""
    # 5 attended out of 10 conducted: 50% attendance
    # (5 + 10) / (10 + 10) = 15/20 = 75% -> Needs 10 consecutive classes
    assert _required_classes(5, 10, 0.75) == 10

    # 7 attended out of 10 conducted: 70% attendance
    # (7 + 2) / (10 + 2) = 9/12 = 75% -> Needs 2 consecutive classes
    assert _required_classes(7, 10, 0.75) == 2

    # Already at 80%: needs 0 classes
    assert _required_classes(8, 10, 0.75) == 0

    # Zero total: needs 0
    assert _required_classes(0, 0, 0.75) == 0


def test_upcoming_lectures_for_student(db):
    """Verify enrolled students receive their upcoming lectures from the timetable."""
    student = db.query(Student).first()
    if not student:
        pytest.skip("No students in DB")

    upcoming = get_upcoming_lectures(db, student.id, limit=5)
    assert isinstance(upcoming, list)
    if upcoming:
        slot = upcoming[0]
        assert "course" in slot
        assert "room" in slot
        assert "start_time" in slot
        assert "end_time" in slot
        assert "teacher_name" in slot
        assert "teacher_code" in slot


def test_student_course_analytics(db):
    """Verify per-course attendance breakdown with 75% criteria."""
    student = db.query(Student).first()
    if not student:
        pytest.skip("No students in DB")

    course_analytics = get_student_course_analytics(db, student.id)
    assert isinstance(course_analytics, list)
    if course_analytics:
        c = course_analytics[0]
        assert "course" in c
        assert "section" in c
        assert "total_lectures" in c
        assert "attended" in c
        assert "absent" in c
        assert "attendance_percentage" in c
        assert "classes_needed_for_75" in c
        assert c["status"] in ("safe", "warning", "danger", "no_data")


def test_teacher_analytics_scoped(db):
    """Verify teacher analytics only returns courses belonging to that teacher."""
    teacher = db.query(UserAccount).filter(UserAccount.role == "teacher").first()
    if not teacher:
        pytest.skip("No teachers in DB")

    result = get_teacher_analytics(db, teacher.username)
    assert result["teacher_username"] == teacher.username
    assert isinstance(result["courses"], list)

    for course in result["courses"]:
        # Verify present vs registered session statistics
        assert "enrolled_students" in course
        assert "finalized_sessions" in course
        assert "overall_attendance_rate" in course
        assert "session_history" in course

        for sess in course["session_history"]:
            assert "expected" in sess
            assert "present" in sess
            assert "absent" in sess
            assert "rate" in sess
            # Present should never exceed expected/registered students
            assert sess["present"] <= sess["expected"]


def test_admin_teacher_overview(db):
    """Verify admin overview contains all teachers and their course turnout."""
    teachers = get_admin_teacher_overview(db)
    assert isinstance(teachers, list)
    assert len(teachers) > 0

    first = teachers[0]
    assert "username" in first
    assert "total_courses" in first
    assert "total_enrolled_students" in first
    assert "average_attendance_rate" in first
    assert "courses" in first


def test_admin_student_detail(db):
    """Verify admin student detail contains overall analytics + per-course breakdown."""
    student = db.query(Student).first()
    if not student:
        pytest.skip("No students in DB")

    detail = get_admin_student_detail(db, student.id)
    assert detail["student_id"] == student.id
    assert "attendance_percentage" in detail
    assert "classes_needed_for_75_percent" in detail
    assert "course_breakdown" in detail
    assert isinstance(detail["course_breakdown"], list)


def test_classroom_classification_metadata(db):
    """Verify classroom classification metadata for college rooms."""
    from backend.routes.classrooms import list_classrooms
    from backend.auth import CurrentUser

    admin_user = CurrentUser(role="admin", username="admin", student_id=None)
    rooms = list_classrooms(db, admin_user)
    assert len(rooms) >= 11

    by_num = {r.room_number: r for r in rooms}
    assert "102B" in by_num
    r102b = by_num["102B"]
    assert r102b.classification == "Core Theory Hall B"
    assert r102b.room_type == "Theory Classroom"
    assert r102b.category == "Core Theory"
    assert len(r102b.courses) >= 2
    assert "Room 102B" in r102b.display_label

    assert "301A" in by_num
    assert "Track I" in by_num["301A"].classification

    assert "207" in by_num
    assert by_num["207"].room_type == "Practical Lab"


def test_course_sections_enriched_metadata(db):
    """Verify course sections return teacher info, room info and display label."""
    from backend.routes.academic import sections
    from backend.auth import CurrentUser

    admin_user = CurrentUser(role="admin", username="admin", student_id=None)
    sec_list = sections(db, admin_user)
    assert len(sec_list) >= 14

    mcn = next((s for s in sec_list if "Mobile Communication and Networks" in s["course"] and not s["course"].endswith("(PR)")), None)
    assert mcn is not None
    assert mcn["teacher_code"] == "NB"
    assert "Mr. Nilesh Bhoskar" in mcn["teacher_name"]
    assert mcn["room_number"] in ("102B", "102A", "101A")
    assert "Mobile Communication and Networks (NB)" in mcn["display_label"]

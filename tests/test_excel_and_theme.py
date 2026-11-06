"""Tests for Excel attendance sheet generation, download endpoints, and timetable auto-seeding."""

from io import BytesIO
import openpyxl
import pytest
from sqlalchemy import select

from backend.auth import CurrentUser
from backend.core.database import SessionLocal
from backend.models import ClassSession, Classroom, Student, Attendance
from backend.models.academic import CourseSection, UserAccount
from backend.routes.sessions import export_session_excel, export_all_sessions_excel
from backend.services.excel_service import generate_session_excel, generate_all_sessions_excel


@pytest.fixture
def db():
    session = SessionLocal()
    try:
        yield session
    finally:
        session.rollback()
        session.close()


def test_generate_session_excel_format(db):
    """Verify that generate_session_excel creates a valid openpyxl workbook with all student statuses."""
    session = db.query(ClassSession).filter(ClassSession.status == "completed").first()
    if not session:
        pytest.skip("No completed session found in DB")

    course_section = db.get(CourseSection, session.section_id) if session.section_id else None
    classroom = db.get(Classroom, session.classroom_id) if session.classroom_id else None

    from backend.models import SessionParticipant
    rows = db.execute(
        select(Student, Attendance)
        .join(SessionParticipant, SessionParticipant.student_id == Student.id)
        .outerjoin(
            Attendance,
            (Attendance.student_id == Student.id) & (Attendance.session_id == session.id),
        )
        .where(SessionParticipant.session_id == session.id)
        .order_by(Student.roll_no)
    ).all()

    excel_bytes = generate_session_excel(session, course_section, classroom, rows)
    assert isinstance(excel_bytes, bytes)
    assert len(excel_bytes) > 1000

    # Verify openpyxl can read the bytes
    wb = openpyxl.load_workbook(BytesIO(excel_bytes))
    ws = wb.active
    assert ws is not None

    # Verify headers and title
    title_cell = ws["A1"].value
    assert "G H RAISONI COLLEGE" in str(title_cell)

    # Verify student data rows are populated
    found_present = False
    found_absent = False
    for r in range(12, 12 + len(rows)):
        status_val = str(ws.cell(row=r, column=5).value).upper()
        if "PRESENT" in status_val:
            found_present = True
        if "ABSENT" in status_val:
            found_absent = True

    assert len(rows) > 0
    # Roster should have students with present and/or absent records
    assert found_present or found_absent


def test_session_excel_download_endpoint(db):
    """Verify export_session_excel endpoint returns an Excel response with proper headers."""
    session = db.query(ClassSession).filter(ClassSession.status == "completed").first()
    if not session:
        pytest.skip("No completed session in DB")

    admin = CurrentUser(role="admin", username="admin")
    response = export_session_excel(session.id, db, admin)

    assert response.status_code == 200
    assert response.media_type == "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    assert "attachment; filename=" in response.headers.get("content-disposition", "")
    assert response.headers.get("content-disposition", "").endswith('.xlsx"')

    # Verify workbook content from response
    wb = openpyxl.load_workbook(BytesIO(response.body))
    assert len(wb.sheetnames) >= 1


def test_all_sessions_excel_download_endpoint(db):
    """Verify export_all_sessions_excel returns multi-sheet master attendance report."""
    admin = CurrentUser(role="admin", username="admin")
    response = export_all_sessions_excel(db, admin)

    assert response.status_code == 200
    assert response.media_type == "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"

    wb = openpyxl.load_workbook(BytesIO(response.body))
    assert "All Attendance Records" in wb.sheetnames
    assert "Sessions Summary" in wb.sheetnames


def test_teacher_can_download_excel_for_their_course(db):
    """Verify teachers can export Excel attendance sheets for their assigned course sessions."""
    session = db.query(ClassSession).filter(ClassSession.section_id.isnot(None)).first()
    if not session:
        pytest.skip("No session with section")

    section = db.get(CourseSection, session.section_id)
    teacher = CurrentUser(role="teacher", username=section.teacher_username)

    response = export_session_excel(session.id, db, teacher)
    assert response.status_code == 200
    assert response.media_type == "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"


def test_timetable_classrooms_and_courses_exist(db):
    """Verify that all 11 college classrooms and all timetable courses are present."""
    from backend.services.timetable_service import CLASSROOM_CLASSIFICATIONS

    all_rooms = {r.room_number: r for r in db.query(Classroom).all()}
    for room_no in CLASSROOM_CLASSIFICATIONS:
        assert room_no in all_rooms, f"Missing room {room_no} from timetable"

    sections = db.query(CourseSection).all()
    assert len(sections) >= 14, f"Expected at least 14 course sections, found {len(sections)}"

    course_names = {s.course for s in sections}
    assert "Mobile Communication and Networks" in course_names
    assert "Embedded System Design" in course_names
    assert "Data Analytics" in course_names
    assert "Java Programming" in course_names
    assert "Web Technology" in course_names

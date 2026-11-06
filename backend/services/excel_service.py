"""Generate professional Excel attendance reports (.xlsx) with student attendance status, metadata, and summaries."""

from io import BytesIO
from datetime import datetime
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

from backend.services.timetable_service import TEACHER_PROFILES, CLASSROOM_CLASSIFICATIONS

# Brand & Status Colors
PRIMARY_NAVY = "1E3A8A"
SECONDARY_SLATE = "0F172A"
HEADER_BG = "2563EB"
BORDER_COLOR = "CBD5E1"

STATUS_STYLES = {
    "present": {
        "label": "PRESENT",
        "fill": PatternFill(start_color="DCFCE7", end_color="DCFCE7", fill_type="solid"),
        "font": Font(name="Calibri", size=11, bold=True, color="166534"),
    },
    "absent": {
        "label": "ABSENT",
        "fill": PatternFill(start_color="FEE2E2", end_color="FEE2E2", fill_type="solid"),
        "font": Font(name="Calibri", size=11, bold=True, color="991B1B"),
    },
    "excused": {
        "label": "EXCUSED",
        "fill": PatternFill(start_color="FEF3C7", end_color="FEF3C7", fill_type="solid"),
        "font": Font(name="Calibri", size=11, bold=True, color="92400E"),
    },
    "late": {
        "label": "LATE",
        "fill": PatternFill(start_color="FFEDD5", end_color="FFEDD5", fill_type="solid"),
        "font": Font(name="Calibri", size=11, bold=True, color="9A3412"),
    },
    "pending": {
        "label": "PENDING",
        "fill": PatternFill(start_color="F1F5F9", end_color="F1F5F9", fill_type="solid"),
        "font": Font(name="Calibri", size=11, color="64748B"),
    },
}

THIN_BORDER = Border(
    left=Side(style="thin", color=BORDER_COLOR),
    right=Side(style="thin", color=BORDER_COLOR),
    top=Side(style="thin", color=BORDER_COLOR),
    bottom=Side(style="thin", color=BORDER_COLOR),
)


def _autofit_columns(ws, min_width=12):
    for col in ws.columns:
        col_letter = get_column_letter(col[0].column)
        max_len = 0
        for cell in col:
            # Skip merged cells with huge values
            if cell.coordinate in ws.merged_cells:
                continue
            if cell.value:
                lines = str(cell.value).split("\n")
                for line in lines:
                    max_len = max(max_len, len(str(line)))
        ws.column_dimensions[col_letter].width = max(max_len + 3, min_width)


def generate_session_excel(session, course_section, classroom, student_rows, reviews=None) -> bytes:
    """Generate a single lecture session Excel attendance workbook."""
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = f"Lecture #{session.id}"
    ws.views.sheetView[0].showGridLines = True

    # 1. Header Banners
    ws.merge_cells("A1:G1")
    title = ws["A1"]
    title.value = "G H RAISONI COLLEGE OF ENGINEERING AND MANAGEMENT, WAGHOLI, PUNE"
    title.font = Font(name="Calibri", size=13, bold=True, color="FFFFFF")
    title.fill = PatternFill(start_color=PRIMARY_NAVY, end_color=PRIMARY_NAVY, fill_type="solid")
    title.alignment = Alignment(horizontal="center", vertical="center")
    ws.row_dimensions[1].height = 28

    ws.merge_cells("A2:G2")
    sub = ws["A2"]
    sub.value = "Department of Electronics & Telecommunication Engineering · Official Attendance Sheet"
    sub.font = Font(name="Calibri", size=11, italic=True, color="E2E8F0")
    sub.fill = PatternFill(start_color=SECONDARY_SLATE, end_color=SECONDARY_SLATE, fill_type="solid")
    sub.alignment = Alignment(horizontal="center", vertical="center")
    ws.row_dimensions[2].height = 22

    # Extract metadata
    course_name = course_section.course if course_section else "General Session"
    sec_name = course_section.section if course_section else "Sem-VII"
    teacher_user = course_section.teacher_username if course_section else "staff"
    t_info = TEACHER_PROFILES.get(teacher_user, (teacher_user, "", ""))
    teacher_name = t_info[0]
    teacher_code = t_info[1]

    room_number = classroom.room_number if classroom else "Unknown"
    c_meta = CLASSROOM_CLASSIFICATIONS.get(room_number, {})
    classroom_desc = f"Room {room_number} ({c_meta.get('classification', 'Classroom')}, {c_meta.get('floor', '')})"

    lecture_date_str = session.started_at.strftime("%Y-%m-%d") if session.started_at else datetime.now().strftime("%Y-%m-%d")
    lecture_time_str = (
        f"{session.started_at.strftime('%H:%M')} – {session.ended_at.strftime('%H:%M')}"
        if session.started_at and session.ended_at
        else (f"{course_section.start_time} – {course_section.end_time}" if course_section else "N/A")
    )

    # 2. Metadata Block (Rows 4-7)
    meta_items = [
        ("Course Name:", f"{course_name} {f'({teacher_code})' if teacher_code else ''}", "Faculty In-Charge:", f"{teacher_name} ({teacher_user})"),
        ("Section / Class:", sec_name, "Classroom:", classroom_desc),
        ("Lecture Date:", lecture_date_str, "Lecture Time:", lecture_time_str),
        ("Session ID:", f"#{session.id} ({session.source.upper()} Camera)", "Session Status:", session.status.upper()),
    ]

    for idx, (l1, v1, l2, v2) in enumerate(meta_items, start=4):
        ws[f"A{idx}"] = l1
        ws[f"A{idx}"].font = Font(name="Calibri", size=10, bold=True, color="475569")
        ws[f"B{idx}"] = v1
        ws[f"B{idx}"].font = Font(name="Calibri", size=10, bold=True, color="0F172A")
        ws.merge_cells(f"B{idx}:C{idx}")

        ws[f"D{idx}"] = l2
        ws[f"D{idx}"].font = Font(name="Calibri", size=10, bold=True, color="475569")
        ws[f"E{idx}"] = v2
        ws[f"E{idx}"].font = Font(name="Calibri", size=10, bold=True, color="0F172A")
        ws.merge_cells(f"E{idx}:G{idx}")
        ws.row_dimensions[idx].height = 20

    # 3. Attendance Summary Box (Row 9)
    total_students = len(student_rows)
    present_count = 0
    absent_count = 0
    excused_count = 0
    late_count = 0

    for _, att in student_rows:
        st = att.status if att else "pending"
        if st in ("present",):
            present_count += 1
        elif st == "late":
            late_count += 1
            present_count += 1
        elif st == "absent":
            absent_count += 1
        elif st == "excused":
            excused_count += 1

    turnout_pct = (present_count / total_students * 100) if total_students > 0 else 0.0

    ws.merge_cells("A9:G9")
    summary_cell = ws["A9"]
    summary_cell.value = (
        f"📊 ATTENDANCE SUMMARY: Total Registered: {total_students}   |   "
        f"✅ Present: {present_count} ({turnout_pct:.1f}%)   |   "
        f"❌ Absent: {absent_count}   |   "
        f"⚠️ Excused: {excused_count}"
    )
    summary_cell.font = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
    summary_cell.fill = PatternFill(start_color="1E293B", end_color="1E293B", fill_type="solid")
    summary_cell.alignment = Alignment(horizontal="center", vertical="center")
    ws.row_dimensions[9].height = 24

    # 4. Table Headers (Row 11)
    headers = [
        "S.No.",
        "Roll Number",
        "Student Name",
        "Department",
        "Attendance Status",
        "Marked At (Time)",
        "Review / Verification Details",
    ]
    for col_idx, h in enumerate(headers, start=1):
        cell = ws.cell(row=11, column=col_idx, value=h)
        cell.font = Font(name="Calibri", size=10, bold=True, color="FFFFFF")
        cell.fill = PatternFill(start_color=HEADER_BG, end_color=HEADER_BG, fill_type="solid")
        cell.alignment = Alignment(horizontal="center" if col_idx in (1, 2, 5, 6) else "left", vertical="center")
        cell.border = THIN_BORDER
    ws.row_dimensions[11].height = 24

    reviews_map = {r.student_id: r for r in reviews} if reviews else {}

    # 5. Populate Data Rows
    row_num = 12
    for s_no, (student, attendance) in enumerate(student_rows, start=1):
        status_key = (attendance.status if attendance else "pending").lower()
        style_info = STATUS_STYLES.get(status_key, STATUS_STYLES["pending"])

        marked_at_str = (
            attendance.marked_at.strftime("%Y-%m-%d %H:%M:%S")
            if attendance and attendance.marked_at
            else "—"
        )

        review_note = "Camera Automated Presence"
        if status_key == "absent":
            review_note = "Absent (Missed or Did Not Attend)"
        elif status_key == "excused":
            rev = reviews_map.get(student.id)
            review_note = f"Excused by {rev.actor}: {rev.reason}" if rev else "Excused Absence"
        elif reviews_map.get(student.id):
            rev = reviews_map.get(student.id)
            review_note = f"Verified by {rev.actor}: {rev.reason}"

        ws.cell(row=row_num, column=1, value=s_no).alignment = Alignment(horizontal="center", vertical="center")
        ws.cell(row=row_num, column=2, value=student.roll_no).alignment = Alignment(horizontal="center", vertical="center")
        ws.cell(row=row_num, column=3, value=student.name).alignment = Alignment(horizontal="left", vertical="center")
        ws.cell(row=row_num, column=4, value=getattr(student, "department", "ENTC")).alignment = Alignment(horizontal="center", vertical="center")

        # Status Cell
        status_cell = ws.cell(row=row_num, column=5, value=style_info["label"])
        status_cell.font = style_info["font"]
        status_cell.fill = style_info["fill"]
        status_cell.alignment = Alignment(horizontal="center", vertical="center")

        ws.cell(row=row_num, column=6, value=marked_at_str).alignment = Alignment(horizontal="center", vertical="center")
        ws.cell(row=row_num, column=7, value=review_note).alignment = Alignment(horizontal="left", vertical="center")

        for col_idx in range(1, 8):
            cell = ws.cell(row=row_num, column=col_idx)
            cell.border = THIN_BORDER
            if col_idx not in (5,):
                cell.font = Font(name="Calibri", size=10, color="1E293B")
                if row_num % 2 == 1:
                    cell.fill = PatternFill(start_color="F8FAFC", end_color="F8FAFC", fill_type="solid")

        ws.row_dimensions[row_num].height = 20
        row_num += 1

    _autofit_columns(ws)

    buffer = BytesIO()
    wb.save(buffer)
    buffer.seek(0)
    return buffer.getvalue()


def generate_all_sessions_excel(sessions_data) -> bytes:
    """Generate a master multi-session Excel sheet with session overview and student records."""
    wb = openpyxl.Workbook()

    # Sheet 1: Master Records
    ws1 = wb.active
    ws1.title = "All Attendance Records"
    ws1.views.sheetView[0].showGridLines = True

    # Header
    ws1.merge_cells("A1:H1")
    t1 = ws1["A1"]
    t1.value = "G H RAISONI COLLEGE OF ENGINEERING AND MANAGEMENT, WAGHOLI, PUNE"
    t1.font = Font(name="Calibri", size=13, bold=True, color="FFFFFF")
    t1.fill = PatternFill(start_color=PRIMARY_NAVY, end_color=PRIMARY_NAVY, fill_type="solid")
    t1.alignment = Alignment(horizontal="center", vertical="center")
    ws1.row_dimensions[1].height = 26

    ws1.merge_cells("A2:H2")
    s1 = ws1["A2"]
    s1.value = f"Comprehensive Academic Attendance Log · Generated on {datetime.now().strftime('%Y-%m-%d %H:%M')}"
    s1.font = Font(name="Calibri", size=10, italic=True, color="E2E8F0")
    s1.fill = PatternFill(start_color=SECONDARY_SLATE, end_color=SECONDARY_SLATE, fill_type="solid")
    s1.alignment = Alignment(horizontal="center", vertical="center")
    ws1.row_dimensions[2].height = 20

    headers = [
        "Session ID",
        "Date",
        "Course Name",
        "Classroom",
        "Faculty",
        "Roll Number",
        "Student Name",
        "Attendance Status",
    ]
    for col_idx, h in enumerate(headers, start=1):
        cell = ws1.cell(row=4, column=col_idx, value=h)
        cell.font = Font(name="Calibri", size=10, bold=True, color="FFFFFF")
        cell.fill = PatternFill(start_color=HEADER_BG, end_color=HEADER_BG, fill_type="solid")
        cell.alignment = Alignment(horizontal="center", vertical="center")
        cell.border = THIN_BORDER
    ws1.row_dimensions[4].height = 24

    row_idx = 5
    summary_rows = []

    for item in sessions_data:
        sess = item["session"]
        sec = item.get("course_section")
        room = item.get("classroom")
        rows = item.get("records", [])

        course_title = sec.course if sec else "Lecture"
        room_no = room.room_number if room else "Room"
        t_user = sec.teacher_username if sec else "staff"
        t_name = TEACHER_PROFILES.get(t_user, (t_user, "", ""))[0]
        sess_date = sess.started_at.strftime("%Y-%m-%d") if sess.started_at else "N/A"

        sess_present = 0
        sess_absent = 0
        sess_excused = 0

        for student, attendance in rows:
            st = (attendance.status if attendance else "pending").lower()
            if st in ("present", "late"):
                sess_present += 1
            elif st == "absent":
                sess_absent += 1
            elif st == "excused":
                sess_excused += 1

            style_info = STATUS_STYLES.get(st, STATUS_STYLES["pending"])

            ws1.cell(row=row_idx, column=1, value=f"#{sess.id}").alignment = Alignment(horizontal="center")
            ws1.cell(row=row_idx, column=2, value=sess_date).alignment = Alignment(horizontal="center")
            ws1.cell(row=row_idx, column=3, value=course_title)
            ws1.cell(row=row_idx, column=4, value=f"Room {room_no}").alignment = Alignment(horizontal="center")
            ws1.cell(row=row_idx, column=5, value=t_name)
            ws1.cell(row=row_idx, column=6, value=student.roll_no).alignment = Alignment(horizontal="center")
            ws1.cell(row=row_idx, column=7, value=student.name)

            st_cell = ws1.cell(row=row_idx, column=8, value=style_info["label"])
            st_cell.font = style_info["font"]
            st_cell.fill = style_info["fill"]
            st_cell.alignment = Alignment(horizontal="center")

            for c in range(1, 9):
                ws1.cell(row=row_idx, column=c).border = THIN_BORDER
                if c != 8:
                    ws1.cell(row=row_idx, column=c).font = Font(name="Calibri", size=10)

            ws1.row_dimensions[row_idx].height = 19
            row_idx += 1

        tot = len(rows)
        pct = (sess_present / tot * 100) if tot > 0 else 0.0
        summary_rows.append({
            "id": sess.id,
            "date": sess_date,
            "course": course_title,
            "room": room_no,
            "teacher": t_name,
            "total": tot,
            "present": sess_present,
            "absent": sess_absent,
            "excused": sess_excused,
            "rate": f"{pct:.1f}%",
        })

    _autofit_columns(ws1)

    # Sheet 2: Sessions Summary
    ws2 = wb.create_sheet(title="Sessions Summary")
    ws2.views.sheetView[0].showGridLines = True

    sum_headers = [
        "Session ID", "Date", "Course", "Room", "Faculty In-Charge",
        "Enrolled", "Present", "Absent", "Excused", "Turnout Rate"
    ]
    for col_idx, h in enumerate(sum_headers, start=1):
        cell = ws2.cell(row=1, column=col_idx, value=h)
        cell.font = Font(name="Calibri", size=10, bold=True, color="FFFFFF")
        cell.fill = PatternFill(start_color=PRIMARY_NAVY, end_color=PRIMARY_NAVY, fill_type="solid")
        cell.alignment = Alignment(horizontal="center", vertical="center")
        cell.border = THIN_BORDER
    ws2.row_dimensions[1].height = 24

    for r_idx, s in enumerate(summary_rows, start=2):
        ws2.cell(row=r_idx, column=1, value=f"#{s['id']}").alignment = Alignment(horizontal="center")
        ws2.cell(row=r_idx, column=2, value=s["date"]).alignment = Alignment(horizontal="center")
        ws2.cell(row=r_idx, column=3, value=s["course"])
        ws2.cell(row=r_idx, column=4, value=f"Room {s['room']}").alignment = Alignment(horizontal="center")
        ws2.cell(row=r_idx, column=5, value=s["teacher"])
        ws2.cell(row=r_idx, column=6, value=s["total"]).alignment = Alignment(horizontal="center")
        ws2.cell(row=r_idx, column=7, value=s["present"]).alignment = Alignment(horizontal="center")
        ws2.cell(row=r_idx, column=8, value=s["absent"]).alignment = Alignment(horizontal="center")
        ws2.cell(row=r_idx, column=9, value=s["excused"]).alignment = Alignment(horizontal="center")

        rate_cell = ws2.cell(row=r_idx, column=10, value=s["rate"])
        rate_cell.alignment = Alignment(horizontal="center")
        rate_cell.font = Font(name="Calibri", size=10, bold=True, color="166534")

        for c in range(1, 11):
            ws2.cell(row=r_idx, column=c).border = THIN_BORDER
            if c != 10:
                ws2.cell(row=r_idx, column=c).font = Font(name="Calibri", size=10)

        ws2.row_dimensions[r_idx].height = 20

    _autofit_columns(ws2)

    buffer = BytesIO()
    wb.save(buffer)
    buffer.seek(0)
    return buffer.getvalue()

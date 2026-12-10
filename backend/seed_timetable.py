"""Seed the timetable, classrooms, courses, teachers, and demo data from GH Raisoni College E&TC timetable.

Run: python -m backend.seed_timetable
"""

from datetime import date, timedelta
from backend.core.database import SessionLocal, engine, Base
from backend.auth import hash_password
from backend.models.timetable import TimetableSlot
from backend.models.classroom import Classroom
from backend.models.academic import CourseSection, SectionEnrollment, UserAccount
from backend.models.student import Student
from backend.models.class_session import ClassSession
from backend.models.session_participant import SessionParticipant
from backend.models.attendance import Attendance
from backend.core.time import now_local

# Teacher directory extracted from the timetable footer
TEACHERS = {
    "NB": ("Mr. Nilesh Bhoskar", "nilesh.bhoskar"),
    "KJ": ("Dr. Kavita Joshi", "kavita.joshi"),
    "PC": ("Dr. Pankajkumar Choudhary", "pankajkumar.choudhary"),
    "SW": ("Dr. Surendra Waghmare", "surendra.waghmare"),
    "AP": ("Dr. Atul Prakash", "atul.prakash"),
    "RP": ("Dr. Rupali Patil", "rupali.patil"),
    "MW": ("Dr. Manisha Waje", "manisha.waje"),
    "SGH": ("Dr. Sudhir Hate", "sudhir.hate"),
    "SL": ("Dr. Shubhangi Lohakpur", "shubhangi.lohakpur"),
    "MB": ("Dr. Meeta Bakuli", "meeta.bakuli"),
    "SJ": ("Ms. Sanchita Jantre", "sanchita.jantre"),
    "DY": ("Mrs. Diksha Yedake", "diksha.yedake"),
    "RT": ("Dr. Rajashree Thosar", "rajashree.thosar"),
}

MON, TUE, WED, THU, FRI, SAT = 0, 1, 2, 3, 4, 5

SLOTS = [
    # MONDAY
    (MON, "09:15", "10:15", "Mobile Communication and Networks", "NB", "102B", None, False),
    (MON, "10:15", "11:15", "Research Methodology", "SGH", "102B", None, False),
    (MON, "11:30", "12:30", "Embedded System Design", "KJ", "301A", "Track I", False),
    (MON, "11:30", "12:30", "Natural Language Processing", "MW", "307B", "Track III", False),
    (MON, "11:30", "12:30", "Java Programming", "MB", "308B", "Track IV", False),
    (MON, "12:30", "13:30", "Automotive Embedded Systems", "SW", "301A", "Track I", False),
    (MON, "12:30", "13:30", "Deep Learning", "SGH", "307B", "Track III", False),
    (MON, "12:30", "13:30", "Cloud Computing", "DY", "308B", "Track IV", False),
    (MON, "14:15", "16:15", "Mobile Communication and Networks", "NB", "207", "Track I", True),
    (MON, "14:15", "16:15", "Data Analytics", "RP", "306A", "Track III", True),
    (MON, "14:15", "16:15", "Web Technology", "SJ", "304B", "Track IV", True),

    # TUESDAY
    (TUE, "09:15", "10:15", "Embedded System Design", "KJ", "301A", "Track I", False),
    (TUE, "09:15", "10:15", "Deep Learning", "SGH", "307B", "Track III", False),
    (TUE, "09:15", "10:15", "Java Programming", "MB", "308B", "Track IV", False),
    (TUE, "10:15", "11:15", "Automotive Embedded Systems", "SW", "301A", "Track I", False),
    (TUE, "10:15", "11:15", "Natural Language Processing", "MW", "307B", "Track III", False),
    (TUE, "10:15", "11:15", "Web Technology", "SJ", "308B", "Track IV", False),
    (TUE, "11:30", "12:30", "Analog VLSI Design", "PC", "301A", "Track I", False),
    (TUE, "11:30", "12:30", "Data Analytics", "RP", "307B", "Track III", False),
    (TUE, "11:30", "12:30", "Software Testing", "RT", "308B", "Track IV", False),
    (TUE, "12:30", "13:30", "Mobile Communication and Networks", "NB", "102A", None, False),
    (TUE, "14:15", "15:15", "System on Chip", "AP", "301A", "Track I", False),
    (TUE, "14:15", "15:15", "Generative AI Systems", "SL", "307B", "Track III", False),
    (TUE, "14:15", "15:15", "Web Technology", "SJ", "308B", "Track IV", False),
    (TUE, "15:15", "16:15", "Research Methodology", "SGH", "102A", None, False),

    # WEDNESDAY
    (WED, "09:15", "10:15", "Analog VLSI Design", "PC", "301A", "Track I", False),
    (WED, "09:15", "10:15", "Deep Learning", "SGH", "307B", "Track III", False),
    (WED, "09:15", "10:15", "Software Testing", "RT", "308B", "Track IV", False),
    (WED, "10:15", "11:15", "System on Chip", "AP", "301A", "Track I", False),
    (WED, "10:15", "11:15", "Generative AI Systems", "SL", "307B", "Track III", False),
    (WED, "10:15", "11:15", "Cloud Computing", "DY", "308B", "Track IV", False),
    (WED, "11:30", "12:30", "Mobile Communication and Networks", "NB", "101A", None, False),
    (WED, "12:30", "13:30", "Automotive Embedded Systems", "SW", "301A", "Track I", False),
    (WED, "12:30", "13:30", "Data Analytics", "RP", "307B", "Track III", False),
    (WED, "12:30", "13:30", "Web Technology", "SJ", "308B", "Track IV", False),
    (WED, "14:15", "16:15", "Analog VLSI Design", "PC", "308B", "Track I", True),
    (WED, "14:15", "16:15", "Mobile Communication and Networks", "NB", "207", None, True),
    (WED, "14:15", "16:15", "Java Programming", "MB", "306A", "Track IV", True),

    # THURSDAY
    (THU, "09:15", "10:15", "Research Methodology", "SGH", "101A", None, False),
    (THU, "10:15", "11:15", "Embedded System Design", "KJ", "301A", "Track I", False),
    (THU, "10:15", "11:15", "Data Analytics", "RP", "307B", "Track III", False),
    (THU, "10:15", "11:15", "Cloud Computing", "DY", "308B", "Track IV", False),
    (THU, "11:30", "12:30", "System on Chip", "AP", "301A", "Track I", False),
    (THU, "11:30", "12:30", "Natural Language Processing", "MW", "307B", "Track III", False),
    (THU, "11:30", "12:30", "Software Testing", "RT", "308B", "Track IV", False),
    (THU, "12:30", "13:30", "Analog VLSI Design", "PC", "301A", "Track I", False),
    (THU, "12:30", "13:30", "Generative AI Systems", "SL", "307B", "Track III", False),
    (THU, "12:30", "13:30", "Java Programming", "MB", "308B", "Track IV", False),
    (THU, "14:15", "16:15", "Embedded System Design", "KJ", "307A", "Track I", True),
    (THU, "14:15", "16:15", "Natural Language Processing", "MW", "306B", "Track III", True),
    (THU, "14:15", "16:15", "Mobile Communication and Networks", "NB", "207", None, True),
]

CLASSROOMS = [
    "102A", "102B", "101A", "301A", "307B", "308B",
    "306A", "304B", "207", "307A", "306B",
]

CLASSROOM_METADATA = {
    "102B": ("Core Theory Hall B", "Core Theory: Mobile Communication & Networks (NB), Research Methodology (SGH)"),
    "102A": ("Core Theory Hall A", "Core Theory: Mobile Communication & Networks (NB), Research Methodology (SGH)"),
    "101A": ("Core Theory Hall C", "Core Theory: Mobile Communication & Networks (NB), Research Methodology (SGH)"),
    "301A": ("Track I Lecture Hall", "Track I: Embedded Systems (KJ), Automotive Embedded (SW), Analog VLSI (PC), SoC (AP)"),
    "307B": ("Track III Lecture Hall", "Track III: NLP (MW), Deep Learning (SGH), Data Analytics (RP), Generative AI (SL)"),
    "308B": ("Track IV Lecture Hall", "Track IV: Java (MB), Cloud Computing (DY), Software Testing (RT), Web Tech (SJ)"),
    "207": ("Networks & Telecom Lab", "Practical Lab: Mobile Communication and Networks PR (NB)"),
    "306A": ("Analytics & Java Lab", "Practical Lab: Data Analytics PR (RP), Java Programming PR (MB)"),
    "304B": ("Web Technology Lab", "Practical Lab: Web Technology PR (SJ)"),
    "307A": ("Embedded Systems Lab", "Practical Lab: Embedded System Design PR (KJ)"),
    "306B": ("VLSI & NLP Lab", "Practical Lab: Analog VLSI Design PR (PC), NLP PR (MW)"),
}

COURSE_DEFINITIONS = [
    ("Mobile Communication and Networks", "ENTC-A", "nilesh.bhoskar", "102B", "0,1,2,3", "09:15", "10:15"),
    ("Research Methodology", "ENTC-A", "sudhir.hate", "102B", "0,1,3", "10:15", "11:15"),
    ("Embedded System Design", "Track-I", "kavita.joshi", "301A", "0,1,3", "11:30", "12:30"),
    ("Natural Language Processing", "Track-III", "manisha.waje", "307B", "0,1,3", "11:30", "12:30"),
    ("Deep Learning", "Track-III", "sudhir.hate", "307B", "0,1,2", "12:30", "13:30"),
    ("Data Analytics", "Track-III", "rupali.patil", "307B", "0,1,2,3", "11:30", "12:30"),
    ("Generative AI Systems", "Track-III", "shubhangi.lohakpur", "307B", "1,2,3", "14:15", "15:15"),
    ("Automotive Embedded Systems", "Track-I", "surendra.waghmare", "301A", "0,1,2", "12:30", "13:30"),
    ("Analog VLSI Design", "Track-I", "pankajkumar.choudhary", "301A", "1,2,3", "11:30", "12:30"),
    ("System on Chip", "Track-I", "atul.prakash", "301A", "1,2,3", "14:15", "15:15"),
    ("Java Programming", "Track-IV", "meeta.bakuli", "308B", "0,1,3", "11:30", "12:30"),
    ("Cloud Computing", "Track-IV", "diksha.yedake", "308B", "0,2,3", "12:30", "13:30"),
    ("Software Testing", "Track-IV", "rajashree.thosar", "308B", "1,2,3", "11:30", "12:30"),
    ("Web Technology", "Track-IV", "sanchita.jantre", "308B", "0,1,2", "14:15", "15:15"),
    ("Mobile Communication and Networks (PR)", "Lab-207", "nilesh.bhoskar", "207", "0,2,3", "14:15", "16:15"),
    ("Data Analytics (PR)", "Lab-306A", "rupali.patil", "306A", "0", "14:15", "16:15"),
    ("Web Technology (PR)", "Lab-304B", "sanchita.jantre", "304B", "0", "14:15", "16:15"),
    ("Analog VLSI Design (PR)", "Lab-306B", "pankajkumar.choudhary", "306B", "2", "14:15", "16:15"),
    ("Java Programming (PR)", "Lab-306A", "meeta.bakuli", "306A", "2", "14:15", "16:15"),
    ("Embedded System Design (PR)", "Lab-307A", "kavita.joshi", "307A", "3", "14:15", "16:15"),
    ("Natural Language Processing (PR)", "Lab-306B", "manisha.waje", "306B", "3", "14:15", "16:15"),
]

DEMO_STUDENTS = [
    ("23ENTC01", "Aarav Sharma", "ENTC", "Final Year", "aarav.sharma"),
    ("23ENTC02", "Ananya Patil", "ENTC", "Final Year", "ananya.patil"),
    ("23ENTC03", "Rohan Deshmukh", "ENTC", "Final Year", "rohan.deshmukh"),
    ("23ENTC04", "Priya Kulkarni", "ENTC", "Final Year", "priya.kulkarni"),
    ("23ENTC05", "Aditya Joshi", "ENTC", "Final Year", "aditya.joshi"),
    ("23ENTC06", "Sneha Shinde", "ENTC", "Final Year", "sneha.shinde"),
    ("23ENTC07", "Varun More", "ENTC", "Final Year", "varun.more"),
    ("23ENTC08", "Tanvi Gaikwad", "ENTC", "Final Year", "tanvi.gaikwad"),
]


def seed():
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        # 1. Classrooms
        rooms_map = {}
        for room_no in CLASSROOMS:
            room = db.query(Classroom).filter(Classroom.room_number == room_no).first()
            meta = CLASSROOM_METADATA.get(room_no, ("Lecture Hall", "Scheduled lecture"))
            if not room:
                room = Classroom(
                    room_number=room_no,
                    lecture=meta[1],
                    start_time="09:15",
                    end_time="16:15",
                )
                db.add(room)
                db.flush()
            else:
                room.lecture = meta[1]
                db.flush()
            rooms_map[room_no] = room.id

        # 2. Teacher User Accounts
        for code, (full_name, username) in TEACHERS.items():
            acc = db.query(UserAccount).filter(UserAccount.username == username).first()
            if not acc:
                db.add(UserAccount(
                    username=username,
                    password_hash=hash_password("Teacher@12345"),
                    role="teacher",
                    status="active",
                ))

        # Admin user
        admin_acc = db.query(UserAccount).filter(UserAccount.username == "admin").first()
        if not admin_acc:
            db.add(UserAccount(
                username="admin",
                password_hash=hash_password("Admin@12345"),
                role="admin",
                status="active",
            ))

        db.flush()

        # 3. Timetable Slots
        db.query(TimetableSlot).delete()
        for weekday, start, end, course, code, room, track, practical in SLOTS:
            db.add(TimetableSlot(
                weekday=weekday,
                start_time=start,
                end_time=end,
                course=course,
                section="ENTC-A",
                teacher_code=code,
                teacher_name=TEACHERS[code][0],
                room=room,
                track=track,
                is_practical=practical,
            ))

        # 4. Students & Student User Accounts
        student_records = []
        for roll_no, name, dept, year, username in DEMO_STUDENTS:
            st = db.query(Student).filter(Student.roll_no == roll_no).first()
            if not st:
                st = Student(
                    roll_no=roll_no,
                    name=name,
                    department=dept,
                    year=year,
                    consent_recorded_at=now_local(),
                )
                db.add(st)
                db.flush()

            st_acc = db.query(UserAccount).filter(UserAccount.username == username).first()
            if not st_acc:
                db.add(UserAccount(
                    username=username,
                    password_hash=hash_password("Student@12345"),
                    role="student",
                    status="active",
                    student_id=st.id,
                ))
            student_records.append(st)

        db.flush()

        # 5. Course Sections & Enrollments
        section_records = []
        for course, section_name, teacher_user, room_no, weekdays, start, end in COURSE_DEFINITIONS:
            sec = db.query(CourseSection).filter(
                CourseSection.course == course,
                CourseSection.section == section_name,
            ).first()
            if not sec:
                sec = CourseSection(
                    course=course,
                    section=section_name,
                    teacher_username=teacher_user,
                    classroom_id=rooms_map.get(room_no, next(iter(rooms_map.values()))),
                    weekdays=weekdays,
                    start_time=start,
                    end_time=end,
                )
                db.add(sec)
                db.flush()

            # Enroll all students in core courses; subset for electives
            is_core = "Track" not in section_name
            enrolled_students = student_records if is_core else student_records[:5]
            for st in enrolled_students:
                if not db.query(SectionEnrollment).filter(
                    SectionEnrollment.section_id == sec.id,
                    SectionEnrollment.student_id == st.id,
                ).first():
                    db.add(SectionEnrollment(section_id=sec.id, student_id=st.id))

            section_records.append(sec)

        db.flush()

        # 6. Past Class Sessions & Realistic Attendance History
        # Generate 10 past lecture dates for core & elective courses
        # so attendance stats, 75% analysis, and visualizations have real data!
        today = date.today()
        base_date = today - timedelta(days=20)

        # Only add sessions if not already present
        if db.query(ClassSession).count() < 10:
            for day_offset in range(16):
                lecture_date = base_date + timedelta(days=day_offset)
                if lecture_date.weekday() >= 5:  # Skip weekends
                    continue

                for sec in section_records[:4]:  # Top 4 courses
                    sess = ClassSession(
                        classroom_id=sec.classroom_id,
                        section_id=sec.id,
                        status="completed",
                        camera_url="[internal-cctv]",
                        source="cctv",
                        started_at=now_local() - timedelta(days=20 - day_offset, hours=2),
                        ended_at=now_local() - timedelta(days=20 - day_offset, hours=1),
                    )
                    db.add(sess)
                    db.flush()

                    enrolled = db.query(SectionEnrollment).filter(
                        SectionEnrollment.section_id == sec.id
                    ).all()

                    for idx, enrollment in enumerate(enrolled):
                        db.add(SessionParticipant(
                            session_id=sess.id,
                            student_id=enrollment.student_id,
                        ))
                        # Create realistic attendance distribution:
                        # Student 0, 1: ~90% attendance
                        # Student 2, 3: ~75% attendance
                        # Student 4, 5: ~60% attendance (below 75% criteria)
                        # Student 6, 7: ~85% attendance
                        is_present = True
                        if enrollment.student_id in (student_records[4].id, student_records[5].id):
                            is_present = (day_offset % 3 != 0)  # ~66%
                        elif enrollment.student_id in (student_records[2].id, student_records[3].id):
                            is_present = (day_offset % 4 != 0)  # ~75%
                        else:
                            is_present = (day_offset % 8 != 0)  # ~88%

                        db.add(Attendance(
                            classroom_id=sec.classroom_id,
                            session_id=sess.id,
                            student_id=enrollment.student_id,
                            attendance_date=lecture_date,
                            marked_at=sess.started_at + timedelta(minutes=10),
                            status="present" if is_present else "absent",
                        ))

        db.commit()
        print("[SUCCESS] Seeded timetable, classrooms, teachers, courses, students, and attendance data successfully!")


if __name__ == "__main__":
    seed()

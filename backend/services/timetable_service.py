"""Resolve upcoming lectures for a student based on timetable and enrollment."""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.core.time import now_local
from backend.models.academic import CourseSection, SectionEnrollment
from backend.models.timetable import TimetableSlot


DAY_NAMES = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]

CLASSROOM_CLASSIFICATIONS = {
    "102B": {
        "classification": "Core Theory Hall B",
        "room_type": "Theory Classroom",
        "category": "Core Theory",
        "floor": "1st Floor",
        "summary": "Core Theory: Mobile Communication & Networks (NB), Research Methodology (SGH)",
        "courses": [
            {"course": "Mobile Communication and Networks", "faculty": "Mr. Nilesh Bhoskar (NB)", "code": "NB", "type": "Theory"},
            {"course": "Research Methodology", "faculty": "Dr. Sudhir Hate (SGH)", "code": "SGH", "type": "Theory"},
        ],
    },
    "102A": {
        "classification": "Core Theory Hall A",
        "room_type": "Theory Classroom",
        "category": "Core Theory",
        "floor": "1st Floor",
        "summary": "Core Theory: Mobile Communication & Networks (NB), Research Methodology (SGH)",
        "courses": [
            {"course": "Mobile Communication and Networks", "faculty": "Mr. Nilesh Bhoskar (NB)", "code": "NB", "type": "Theory"},
            {"course": "Research Methodology", "faculty": "Dr. Sudhir Hate (SGH)", "code": "SGH", "type": "Theory"},
        ],
    },
    "101A": {
        "classification": "Core Theory Hall C",
        "room_type": "Theory Classroom",
        "category": "Core Theory",
        "floor": "1st Floor",
        "summary": "Core Theory: Mobile Communication & Networks (NB), Research Methodology (SGH)",
        "courses": [
            {"course": "Mobile Communication and Networks", "faculty": "Mr. Nilesh Bhoskar (NB)", "code": "NB", "type": "Theory"},
            {"course": "Research Methodology", "faculty": "Dr. Sudhir Hate (SGH)", "code": "SGH", "type": "Theory"},
        ],
    },
    "301A": {
        "classification": "Track I Lecture Hall",
        "room_type": "Elective Hall",
        "category": "Professional Elective Track I",
        "floor": "3rd Floor",
        "summary": "Track I: Embedded Systems (KJ), Automotive Embedded (SW), Analog VLSI (PC), SoC (AP)",
        "courses": [
            {"course": "Embedded System Design", "faculty": "Dr. Kavita Joshi (KJ)", "code": "KJ", "type": "Track I Theory"},
            {"course": "Automotive Embedded Systems", "faculty": "Dr. Surendra Waghmare (SW)", "code": "SW", "type": "Track I Theory"},
            {"course": "Analog VLSI Design", "faculty": "Dr. Pankajkumar Choudhary (PC)", "code": "PC", "type": "Track I Theory"},
            {"course": "System on Chip", "faculty": "Dr. Atul Prakash (AP)", "code": "AP", "type": "Track I Theory"},
        ],
    },
    "307B": {
        "classification": "Track III Lecture Hall",
        "room_type": "Elective Hall",
        "category": "Professional Elective Track III",
        "floor": "3rd Floor",
        "summary": "Track III: NLP (MW), Deep Learning (SGH), Data Analytics (RP), Generative AI (SL)",
        "courses": [
            {"course": "Natural Language Processing", "faculty": "Dr. Manisha Waje (MW)", "code": "MW", "type": "Track III Theory"},
            {"course": "Deep Learning", "faculty": "Dr. Sudhir Hate (SGH)", "code": "SGH", "type": "Track III Theory"},
            {"course": "Data Analytics", "faculty": "Dr. Rupali Patil (RP)", "code": "RP", "type": "Track III Theory"},
            {"course": "Generative AI Systems", "faculty": "Dr. Shubhangi Lohakpur (SL)", "code": "SL", "type": "Track III Theory"},
        ],
    },
    "308B": {
        "classification": "Track IV Lecture Hall",
        "room_type": "Elective Hall",
        "category": "Professional Elective Track IV",
        "floor": "3rd Floor",
        "summary": "Track IV: Java (MB), Cloud Computing (DY), Software Testing (RT), Web Tech (SJ)",
        "courses": [
            {"course": "Java Programming", "faculty": "Dr. Meeta Bakuli (MB)", "code": "MB", "type": "Track IV Theory"},
            {"course": "Cloud Computing", "faculty": "Mrs. Diksha Yedake (DY)", "code": "DY", "type": "Track IV Theory"},
            {"course": "Software Testing", "faculty": "Dr. Rajashree Thosar (RT)", "code": "RT", "type": "Track IV Theory"},
            {"course": "Web Technology", "faculty": "Ms. Sanchita Jantre (SJ)", "code": "SJ", "type": "Track IV Theory"},
            {"course": "Analog VLSI Design", "faculty": "Dr. Pankajkumar Choudhary (PC)", "code": "PC", "type": "Track I Theory"},
        ],
    },
    "207": {
        "classification": "Networks & Telecom Lab",
        "room_type": "Practical Lab",
        "category": "Hardware & Communications Lab",
        "floor": "2nd Floor",
        "summary": "Practical Lab: Mobile Communication and Networks PR (NB)",
        "courses": [
            {"course": "Mobile Communication and Networks (PR)", "faculty": "Mr. Nilesh Bhoskar (NB)", "code": "NB", "type": "Practical Lab"},
        ],
    },
    "306A": {
        "classification": "Data Analytics & Computing Lab",
        "room_type": "Practical Lab",
        "category": "Computing & Analytics Lab",
        "floor": "3rd Floor",
        "summary": "Practical Lab: Data Analytics PR (RP) & Java Programming PR (MB)",
        "courses": [
            {"course": "Data Analytics (PR)", "faculty": "Dr. Rupali Patil (RP)", "code": "RP", "type": "Practical Lab"},
            {"course": "Java Programming (PR)", "faculty": "Dr. Meeta Bakuli (MB)", "code": "MB", "type": "Practical Lab"},
        ],
    },
    "304B": {
        "classification": "Web Technology Lab",
        "room_type": "Practical Lab",
        "category": "Software & Web Systems Lab",
        "floor": "3rd Floor",
        "summary": "Practical Lab: Web Technology PR (SJ)",
        "courses": [
            {"course": "Web Technology (PR)", "faculty": "Ms. Sanchita Jantre (SJ)", "code": "SJ", "type": "Practical Lab"},
        ],
    },
    "307A": {
        "classification": "Embedded Systems Lab",
        "room_type": "Practical Lab",
        "category": "Embedded Systems Lab",
        "floor": "3rd Floor",
        "summary": "Practical Lab: Embedded System Design PR (KJ)",
        "courses": [
            {"course": "Embedded System Design (PR)", "faculty": "Dr. Kavita Joshi (KJ)", "code": "KJ", "type": "Practical Lab"},
        ],
    },
    "306B": {
        "classification": "VLSI & NLP Lab",
        "room_type": "Practical Lab",
        "category": "VLSI & NLP Lab",
        "floor": "3rd Floor",
        "summary": "Practical Lab: Analog VLSI Design PR (PC) & NLP PR (MW)",
        "courses": [
            {"course": "Analog VLSI Design (PR)", "faculty": "Dr. Pankajkumar Choudhary (PC)", "code": "PC", "type": "Practical Lab"},
            {"course": "Natural Language Processing (PR)", "faculty": "Dr. Manisha Waje (MW)", "code": "MW", "type": "Practical Lab"},
        ],
    },
}

TEACHER_PROFILES = {
    "nilesh.bhoskar": ("Mr. Nilesh Bhoskar", "NB", "PC-Mobile Communication and Networks"),
    "kavita.joshi": ("Dr. Kavita Joshi", "KJ", "PE-II: Embedded System Design (Track I)"),
    "pankajkumar.choudhary": ("Dr. Pankajkumar Choudhary", "PC", "PE-III: Analog VLSI Design (Track I)"),
    "surendra.waghmare": ("Dr. Surendra Waghmare", "SW", "PE-IV: Automotive Embedded Systems (Track I)"),
    "atul.prakash": ("Dr. Atul Prakash", "AP", "PE-V: System on Chip (Track I)"),
    "rupali.patil": ("Dr. Rupali Patil", "RP", "PE-II: Data Analytics (Track III)"),
    "manisha.waje": ("Dr. Manisha Waje", "MW", "PE-III: Natural Language Processing (Track III)"),
    "sudhir.hate": ("Dr. Sudhir Hate", "SGH", "PE-IV: Deep Learning / Research Methodology"),
    "shubhangi.lohakpur": ("Dr. Shubhangi Lohakpur", "SL", "PE-V: Generative AI Systems (Track III)"),
    "meeta.bakuli": ("Dr. Meeta Bakuli", "MB", "PE-II: Java Programming (Track IV)"),
    "sanchita.jantre": ("Ms. Sanchita Jantre", "SJ", "PE-III: Web Technology (Track IV)"),
    "diksha.yedake": ("Mrs. Diksha Yedake", "DY", "PE-IV: Cloud Computing (Track IV)"),
    "rajashree.thosar": ("Dr. Rajashree Thosar", "RT", "PE-V: Software Testing (Track IV)"),
}


def get_upcoming_lectures(db: Session, student_id: int, limit: int = 10) -> list[dict]:
    """Return the next *limit* timetable slots for courses the student is enrolled in.

    Slots are matched by course name against the student's enrolled CourseSections.
    We look at slots from now until the end of the week and into the next week.
    """
    now = now_local()
    current_weekday = now.weekday()  # Monday=0
    current_time = now.strftime("%H:%M")

    # Get all courses the student is enrolled in
    enrolled = db.execute(
        select(CourseSection.course, CourseSection.section)
        .join(SectionEnrollment, SectionEnrollment.section_id == CourseSection.id)
        .where(SectionEnrollment.student_id == student_id)
    ).all()
    enrolled_courses = {row.course for row in enrolled}

    if not enrolled_courses:
        return []

    # Get all timetable slots for enrolled courses
    all_slots = list(db.scalars(
        select(TimetableSlot)
        .where(TimetableSlot.course.in_(enrolled_courses))
        .order_by(TimetableSlot.weekday, TimetableSlot.start_time)
    ).all())

    if not all_slots:
        return []

    # Build upcoming list: today's remaining slots + next days
    upcoming = []

    for offset in range(7):
        target_day = (current_weekday + offset) % 7
        day_slots = [s for s in all_slots if s.weekday == target_day]

        for slot in day_slots:
            # Skip slots that already started today
            if offset == 0 and slot.start_time <= current_time:
                continue

            upcoming.append({
                "course": slot.course,
                "track": slot.track,
                "teacher_code": slot.teacher_code,
                "teacher_name": slot.teacher_name,
                "room": slot.room,
                "start_time": slot.start_time,
                "end_time": slot.end_time,
                "weekday": target_day,
                "day_name": DAY_NAMES[target_day],
                "is_practical": slot.is_practical,
                "is_today": offset == 0,
                "days_away": offset,
            })

            if len(upcoming) >= limit:
                return upcoming

    return upcoming


def get_today_schedule(db: Session, student_id: int) -> list[dict]:
    """Return all timetable slots for today for enrolled courses."""
    now = now_local()
    current_weekday = now.weekday()
    current_time = now.strftime("%H:%M")

    enrolled_courses = set(db.scalars(
        select(CourseSection.course)
        .join(SectionEnrollment, SectionEnrollment.section_id == CourseSection.id)
        .where(SectionEnrollment.student_id == student_id)
    ).all())

    if not enrolled_courses:
        return []

    slots = list(db.scalars(
        select(TimetableSlot)
        .where(TimetableSlot.course.in_(enrolled_courses), TimetableSlot.weekday == current_weekday)
        .order_by(TimetableSlot.start_time)
    ).all())

    return [
        {
            "course": slot.course,
            "track": slot.track,
            "teacher_code": slot.teacher_code,
            "teacher_name": slot.teacher_name,
            "room": slot.room,
            "start_time": slot.start_time,
            "end_time": slot.end_time,
            "is_practical": slot.is_practical,
            "status": "completed" if slot.end_time <= current_time else ("ongoing" if slot.start_time <= current_time else "upcoming"),
        }
        for slot in slots
    ]


def get_full_timetable(db: Session) -> list[dict]:
    """Return the complete timetable for display."""
    slots = list(db.scalars(
        select(TimetableSlot).order_by(TimetableSlot.weekday, TimetableSlot.start_time)
    ).all())

    return [
        {
            "id": slot.id,
            "course": slot.course,
            "section": slot.section,
            "track": slot.track,
            "teacher_code": slot.teacher_code,
            "teacher_name": slot.teacher_name,
            "room": slot.room,
            "start_time": slot.start_time,
            "end_time": slot.end_time,
            "weekday": slot.weekday,
            "day_name": DAY_NAMES[slot.weekday],
            "is_practical": slot.is_practical,
        }
        for slot in slots
    ]

from backend.models.attendance import Attendance
from backend.models.camera import Camera
from backend.models.class_session import ClassSession
from backend.models.classroom import Classroom
from backend.models.face_embedding import FaceEmbedding
from backend.models.recognition_event import RecognitionEvent
from backend.models.student import Student
from backend.models.session_participant import SessionParticipant
from backend.models.timetable import TimetableSlot

__all__ = [
    "Attendance",
    "AttendanceReview",
    "Camera",
    "ClassSession",
    "Classroom",
    "CourseSection",
    "FaceEmbedding",
    "RecognitionEvent",
    "SectionEnrollment",
    "SessionParticipant",
    "Student",
    "TimetableSlot",
]

from backend.models.academic import CourseSection, SectionEnrollment, AttendanceReview

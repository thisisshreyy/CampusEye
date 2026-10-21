"""Persistent lecture rosters and append-only teacher decisions."""

from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from backend.core.database import Base
from backend.core.time import now_local


class CourseSection(Base):
    """A course offering; each completed CCTV session represents one lecture."""

    __tablename__ = "course_sections"
    id: Mapped[int] = mapped_column(primary_key=True)
    course: Mapped[str] = mapped_column(String(150))
    section: Mapped[str] = mapped_column(String(80))
    teacher_username: Mapped[str] = mapped_column(String(100))
    classroom_id: Mapped[int] = mapped_column(ForeignKey("classrooms.id"))
    weekdays: Mapped[str] = mapped_column(String(20))  # Monday=0 through Sunday=6.
    start_time: Mapped[str] = mapped_column(String(5))
    end_time: Mapped[str] = mapped_column(String(5))
    __table_args__ = (UniqueConstraint("course", "section"),)


class SectionEnrollment(Base):
    """Current enrollment; session participants remain a historical snapshot."""

    __tablename__ = "section_enrollments"
    id: Mapped[int] = mapped_column(primary_key=True)
    section_id: Mapped[int] = mapped_column(ForeignKey("course_sections.id", ondelete="CASCADE"))
    student_id: Mapped[int] = mapped_column(ForeignKey("students.id", ondelete="CASCADE"))
    __table_args__ = (UniqueConstraint("section_id", "student_id"),)


class AttendanceReview(Base):
    """Record the actor, reason, and before/after values for each correction."""

    __tablename__ = "attendance_reviews"
    id: Mapped[int] = mapped_column(primary_key=True)
    session_id: Mapped[int] = mapped_column(ForeignKey("class_sessions.id", ondelete="CASCADE"))
    student_id: Mapped[int] = mapped_column(ForeignKey("students.id", ondelete="CASCADE"))
    actor: Mapped[str] = mapped_column(String(100))
    previous_status: Mapped[str] = mapped_column(String(20))
    status: Mapped[str] = mapped_column(String(20))
    reason: Mapped[str] = mapped_column(String(500))
    reviewed_at: Mapped[datetime] = mapped_column(DateTime, default=now_local)


class UserAccount(Base):
    """Database credentials with an approval gate for public teacher signup.

    Existing and administrator-provisioned accounts are active by default.
    Pending or rejected accounts cannot obtain or use access tokens.
    """

    __tablename__ = "user_accounts"
    id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(String(100), unique=True)
    password_hash: Mapped[str] = mapped_column(String(300))
    role: Mapped[str] = mapped_column(String(20))
    status: Mapped[str] = mapped_column(String(20), default="active", server_default="active")
    reviewed_by: Mapped[str | None] = mapped_column(String(100), nullable=True)
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    student_id: Mapped[int | None] = mapped_column(
        ForeignKey("students.id", ondelete="CASCADE"), nullable=True
    )


class AttendanceCorrection(Base):
    """Preserve staff decisions for device-camera marks outside lecture sessions."""

    __tablename__ = "attendance_corrections"
    id: Mapped[int] = mapped_column(primary_key=True)
    attendance_id: Mapped[int] = mapped_column(ForeignKey("attendance.id", ondelete="CASCADE"))
    actor: Mapped[str] = mapped_column(String(100))
    previous_status: Mapped[str] = mapped_column(String(20))
    status: Mapped[str] = mapped_column(String(20))
    reason: Mapped[str] = mapped_column(String(500))
    reviewed_at: Mapped[datetime] = mapped_column(DateTime, default=now_local)

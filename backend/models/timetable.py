"""Weekly timetable slots for automatic upcoming-lecture resolution."""

from sqlalchemy import ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from backend.core.database import Base


class TimetableSlot(Base):
    """One scheduled lecture period in the weekly timetable.

    Weekday uses the same convention as CourseSection: Monday=0 … Sunday=6.
    Times are stored as HH:MM strings for direct comparison with CourseSection.
    """

    __tablename__ = "timetable_slots"

    id: Mapped[int] = mapped_column(primary_key=True)
    weekday: Mapped[int] = mapped_column(Integer, nullable=False)
    start_time: Mapped[str] = mapped_column(String(5), nullable=False)
    end_time: Mapped[str] = mapped_column(String(5), nullable=False)
    course: Mapped[str] = mapped_column(String(150), nullable=False)
    section: Mapped[str] = mapped_column(String(80), nullable=False, default="A")
    teacher_code: Mapped[str] = mapped_column(String(10), nullable=False)
    teacher_name: Mapped[str] = mapped_column(String(150), nullable=False)
    room: Mapped[str] = mapped_column(String(50), nullable=False)
    track: Mapped[str | None] = mapped_column(String(50), nullable=True)
    is_practical: Mapped[bool] = mapped_column(default=False, server_default="0")

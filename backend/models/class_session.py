from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.core.database import Base
from backend.core.time import now_local


class ClassSession(Base):
    __tablename__ = "class_sessions"

    id: Mapped[int] = mapped_column(primary_key=True)
    classroom_id: Mapped[int] = mapped_column(
        ForeignKey("classrooms.id", ondelete="CASCADE"), nullable=False
    )
    started_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=now_local)
    ended_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="running")
    camera_url: Mapped[str] = mapped_column(String(4096), nullable=False)

    # Browser lectures share the roster and correction lifecycle with CCTV.
    source: Mapped[str] = mapped_column(String(20), default="cctv", server_default="cctv")
    scheduled_end_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    last_frame_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    section_id: Mapped[int | None] = mapped_column(ForeignKey("course_sections.id"), nullable=True)

    classroom = relationship("Classroom")

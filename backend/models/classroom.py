from datetime import datetime

from sqlalchemy import DateTime, String
from sqlalchemy.orm import Mapped, mapped_column

from backend.core.database import Base
from backend.core.time import now_local


class Classroom(Base):
    __tablename__ = "classrooms"

    id: Mapped[int] = mapped_column(primary_key=True)
    room_number: Mapped[str] = mapped_column(String(50), unique=True, nullable=False)
    lecture: Mapped[str] = mapped_column(String(150), nullable=False, default="Open session")
    start_time: Mapped[str] = mapped_column(String(10), nullable=False, default="09:00")
    end_time: Mapped[str] = mapped_column(String(10), nullable=False, default="10:00")
    camera_name: Mapped[str | None] = mapped_column(String(150), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=now_local)

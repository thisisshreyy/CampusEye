from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from backend.auth import CurrentUser, require_admin, require_staff, require_user
from backend.core.database import get_db
from backend.services.analytics_service import (
    get_department_analytics,
    get_classroom_analytics,
    get_session_analytics,
    get_overview_analytics,
    get_student_analytics,
    get_student_course_analytics,
    get_teacher_analytics,
    get_admin_teacher_overview,
    get_admin_student_detail,
)

router = APIRouter(prefix="/analytics", tags=["analytics"])


@router.get("/overview")
def analytics_overview(db: Session = Depends(get_db)):
    return get_overview_analytics(db)


@router.get("/departments")
def analytics_departments(db: Session = Depends(get_db)):
    return get_department_analytics(db)


@router.get("/students/{student_id}")
def analytics_student(student_id: int, db: Session = Depends(get_db)):
    try:
        return get_student_analytics(db, student_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get("/classrooms/{classroom_id}")
def analytics_classroom(classroom_id: int, db: Session = Depends(get_db)):
    try:
        return get_classroom_analytics(db, classroom_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get("/sessions/{session_id}")
def analytics_session(session_id: int, db: Session = Depends(get_db)):
    try:
        return get_session_analytics(db, session_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get("/students/{student_id}/courses")
def analytics_student_courses(student_id: int, db: Session = Depends(get_db)):
    """Per-course attendance breakdown for a student."""
    try:
        return get_student_course_analytics(db, student_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get("/teacher/{username}")
def analytics_teacher(
    username: str,
    db: Session = Depends(get_db),
    user: CurrentUser = Depends(require_staff),
):
    """Course analytics for a specific teacher. Teachers see only their own data."""
    if user.role != "admin" and user.username != username:
        raise HTTPException(403, "You can only view your own analytics")
    return get_teacher_analytics(db, username)


@router.get("/teachers")
def analytics_teachers(
    db: Session = Depends(get_db),
    _: CurrentUser = Depends(require_admin),
):
    """Admin overview of all teachers with aggregate performance."""
    return get_admin_teacher_overview(db)


@router.get("/admin/students/{student_id}")
def analytics_admin_student(
    student_id: int,
    db: Session = Depends(get_db),
    _: CurrentUser = Depends(require_admin),
):
    """Admin drill-down into a single student with per-course breakdown."""
    try:
        return get_admin_student_detail(db, student_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc

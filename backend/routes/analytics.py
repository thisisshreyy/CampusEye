from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from backend.core.database import get_db
from backend.services.analytics_service import (
    get_department_analytics,
    get_classroom_analytics,
    get_session_analytics,
    get_overview_analytics,
    get_student_analytics,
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

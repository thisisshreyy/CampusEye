import os

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session

from backend.auth import CurrentUser, require_admin
from backend.core.database import get_db
from backend.services.admin_service import delete_all_students

router = APIRouter(prefix="/admin", tags=["Admin"])


@router.get("/verify")
def verify_admin(_: CurrentUser = Depends(require_admin)):
    return {"authenticated": True, "role": "admin"}


@router.delete("/students")
def clear_students(
    request: Request,
    db: Session = Depends(get_db),
    _: CurrentUser = Depends(require_admin),
):
    """Protected development/demo helper to clear all students and dependent records."""
    if os.getenv("APP_ENV", "development").strip().lower() == "production":
        raise HTTPException(status_code=403, detail="Student data cleanup is disabled in production")
    deleted = delete_all_students(db)
    request.app.state.recognition_service.matcher.clear()
    return {
        "success": True,
        "deleted_students": deleted,
        "message": f"Deleted {deleted} student(s) and related records",
    }

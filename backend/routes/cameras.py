"""Camera registry with encrypted credentials and redacted API responses."""

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field, field_validator
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.auth import CurrentUser, require_admin, require_staff
from backend.models.academic import CourseSection
from backend.core.database import get_db
from backend.models import Camera, Classroom
from backend.services.camera_security import protect_url, validate_camera_url

router = APIRouter(prefix="/cameras", tags=["Cameras"])


class CameraInput(BaseModel):
    classroom_id: int
    name: str = Field(min_length=1, max_length=150)
    rtsp_url: str = Field(min_length=8, max_length=1000)
    enabled: bool = True

    @field_validator("rtsp_url")
    @classmethod
    def validate_url(cls, value):
        return validate_camera_url(value)


def camera_response(camera):
    return {
        "id": camera.id,
        "classroom_id": camera.classroom_id,
        "name": camera.name,
        "enabled": camera.enabled,
    }


@router.get("")
def cameras(db: Session = Depends(get_db), user: CurrentUser = Depends(require_staff)):
    statement = select(Camera)
    if user.role != "admin":
        statement = statement.where(Camera.classroom_id.in_(select(CourseSection.classroom_id).where(CourseSection.teacher_username == user.username)))
    return [camera_response(item) for item in db.scalars(statement.order_by(Camera.id))]


@router.post("", dependencies=[Depends(require_admin)])
def create_camera(payload: CameraInput, db: Session = Depends(get_db)):
    if not db.get(Classroom, payload.classroom_id):
        raise HTTPException(422, "Classroom not found")
    camera = Camera(
        classroom_id=payload.classroom_id,
        name=payload.name,
        rtsp_url=protect_url(payload.rtsp_url),
        enabled=payload.enabled,
    )
    db.add(camera)
    db.commit()
    return camera_response(camera)


@router.put("/{camera_id}", dependencies=[Depends(require_admin)])
def update_camera(camera_id: int, payload: CameraInput, db: Session = Depends(get_db)):
    """Replacing a URL rotates credentials without returning the old secret."""
    camera = db.get(Camera, camera_id)
    if camera is None:
        raise HTTPException(404, "Camera not found")
    if not db.get(Classroom, payload.classroom_id):
        raise HTTPException(422, "Classroom not found")
    camera.classroom_id, camera.name, camera.enabled = (
        payload.classroom_id,
        payload.name,
        payload.enabled,
    )
    camera.rtsp_url = protect_url(payload.rtsp_url)
    db.commit()
    return camera_response(camera)

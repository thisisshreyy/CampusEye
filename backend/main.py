from contextlib import asynccontextmanager
from datetime import date
import logging
import os

import cv2
import numpy as np
import onnxruntime as ort
from fastapi import Depends, FastAPI, File, Form, HTTPException, Query, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from ai.config import (
    FACE_DETECTION_MODEL_PATH,
    FACE_RECOGNITION_MODEL_PATH,
    FACE_MODEL_PACK,
    FACE_DETECTION_MODEL_SHA256,
    FACE_RECOGNITION_MODEL_SHA256,
    AI_EXECUTION_PROVIDERS,
)
from ai.detection.detector import FaceDetector
from ai.embeddings.encoder import FaceEncoder
from ai.model_integrity import verify_sha256
from ai.validation.quality import FaceQualityValidator
from ai.validation.detection_quality import FaceDetectionQualityGate
from backend.core.database import SessionLocal, get_db
from backend.core.time import now_local
from starlette.concurrency import run_in_threadpool
from backend.auth import require_admin, validate_access_token
from backend.models import ClassSession, Classroom, FaceEmbedding
from backend.routes.admin import router as admin_router
from backend.routes.academic import router as academic_router
from backend.routes.cameras import router as cameras_router
from backend.routes.reviews import router as reviews_router
from backend.routes.auth import router as auth_router
from backend.routes.registration import router as registration_router
from backend.routes.analytics import router as analytics_router
from backend.routes.classrooms import router as classrooms_router
from backend.routes.sessions import router as sessions_router
from backend.routes.device_sessions import router as device_sessions_router
from backend.services.enrollment_service import (
    extract_enrollment_samples,
    validate_upload as _validate_upload,
)
from backend.services.cctv_service import CCTVService
from backend.services.device_lecture_service import DeviceLectureService
from backend.schemas import (
    AttendanceMarkRequest,
    AttendanceRecordResponse,
    AttendanceResult,
    StudentRegistrationResponse,
    StudentResponse,
)
from backend.services.recognition_service import RecognitionService
from backend.services.report_service import (
    get_attendance_records,
    get_student_attendance,
    list_students,
)
from backend.services.student_service import (
    create_student,
    get_student_by_id,
    get_student_by_roll_no,
)


logger = logging.getLogger("campuseye.api")


def _cors_origins():
    raw = os.getenv("CORS_ORIGINS")
    if not raw and os.getenv("APP_ENV", "development").strip().lower() == "production":
        raise RuntimeError("CORS_ORIGINS must be configured in production")
    if not raw:
        return [
            "http://localhost:5173",
            "http://127.0.0.1:5173",
            "http://localhost:3000",
            "http://127.0.0.1:3000",
        ]
    return [origin.strip() for origin in raw.split(",") if origin.strip()]


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.ai_ready = False
    logger.info("Loading AI models")
    try:
        available_providers = set(ort.get_available_providers())
        missing_providers = [provider for provider in AI_EXECUTION_PROVIDERS if provider not in available_providers]
        if missing_providers:
            raise RuntimeError(f"Configured execution providers are unavailable: {missing_providers}")
        if _production:
            verify_sha256(FACE_DETECTION_MODEL_PATH, FACE_DETECTION_MODEL_SHA256)
            verify_sha256(FACE_RECOGNITION_MODEL_PATH, FACE_RECOGNITION_MODEL_SHA256)
        app.state.detector = FaceDetector(
            model_path=FACE_DETECTION_MODEL_PATH,
            providers=AI_EXECUTION_PROVIDERS,
            model_name=FACE_MODEL_PACK,
        )
        app.state.encoder = FaceEncoder(
            model_name=FACE_RECOGNITION_MODEL_PATH or FACE_MODEL_PACK,
            providers=AI_EXECUTION_PROVIDERS,
        )
        app.state.validator = FaceQualityValidator()
        app.state.detection_gate = FaceDetectionQualityGate()
        app.state.recognition_service = RecognitionService()
        app.state.cctv_service = CCTVService(
            app.state.detector, app.state.encoder, app.state.recognition_service
        )
        with SessionLocal() as db:
            app.state.recognition_service.load_embeddings(db)
            for session in db.query(ClassSession).filter(ClassSession.status == "running").all():
                session.status = "incomplete"
                session.ended_at = now_local()
            db.commit()
            try:
                from backend.models.academic import CourseSection
                if db.query(Classroom).count() < 11 or db.query(CourseSection).count() < 14:
                    from backend.seed_timetable import seed as seed_timetable
                    logger.info("Auto-seeding college timetable classrooms and courses")
                    seed_timetable()
            except Exception:
                logger.exception("Could not auto-seed timetable")
        app.state.device_lecture_service = DeviceLectureService(
            app.state.detector, app.state.encoder, app.state.recognition_service,
            app.state.cctv_service._inference_lock,
        )
        app.state.device_lecture_service.start_monitor()
        app.state.ai_ready = True
        logger.info("AI models loaded successfully")
    except Exception:
        logger.exception("AI model initialization failed")
        raise
    yield
    if hasattr(app.state, "device_lecture_service"):
        app.state.device_lecture_service.shutdown()
    if hasattr(app.state, "cctv_service"):
        app.state.cctv_service.stop_all()
    logger.info("Shutting down CampusEye API")


_production = os.getenv("APP_ENV", "development").strip().lower() == "production"

app = FastAPI(
    title="CampusEye API",
    description="AI-powered campus attendance system",
    version="1.1.0",
    lifespan=lifespan,
    docs_url=None if _production else "/docs",
    redoc_url=None if _production else "/redoc",
)

@app.middleware("http")
async def production_auth(request: Request, call_next):
    if request.method != "OPTIONS":
        public = {"/", "/health", "/health/ready", "/health/ai", "/auth/login", "/auth/register", "/auth/register/student"}
        path = request.url.path.rstrip("/") or "/"
        if path not in public:
            user = await run_in_threadpool(validate_access_token, request.headers.get("authorization"))
            if user is None:
                return JSONResponse(status_code=401, content={"detail": "Authentication required"})
            if user.role not in {"admin", "teacher", "student"}:
                return JSONResponse(status_code=403, content={"detail": "Unsupported account role"})
            if user.role == "student" and path not in {"/portal", "/auth/me", "/timetable"}:
                return JSONResponse(status_code=403, content={"detail": "Use your private student portal"})
            if user.role == "teacher":
                allowed = (path in {"/auth/me", "/sections", "/cameras", "/classrooms", "/sessions", "/timetable"}
                           and (request.method == "GET" or (request.method == "POST" and path in {"/sessions", "/sections"}))) or path.startswith(("/sessions/", "/reviews/", "/analytics/teacher", "/analytics/sessions/"))
                allowed = allowed or (path == "/teaching/options" and request.method == "GET") or (path.startswith("/sections/") and request.method == "PUT")
                if not allowed:
                    return JSONResponse(status_code=403, content={"detail": "Use your assigned course sessions"})
    response = await call_next(request)
    if _production:
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    return response

app.add_middleware(
    CORSMiddleware,
    allow_origins=_cors_origins(),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router)
app.include_router(registration_router)
app.include_router(admin_router)
app.include_router(analytics_router)
app.include_router(classrooms_router)
app.include_router(sessions_router)
app.include_router(device_sessions_router)
app.include_router(academic_router)
app.include_router(cameras_router)
app.include_router(reviews_router)


@app.get("/")
def root():
    return {"message": "CampusEye API is running", "version": app.version}


@app.get("/health")
def health_check():
    return {"status": "healthy"}


@app.get("/health/ready")
def readiness_check(db: Session = Depends(get_db)):
    try:
        db.execute(text("SELECT 1"))
    except Exception as exc:
        raise HTTPException(status_code=503, detail="Database is not ready") from exc
    if not getattr(app.state, "ai_ready", False):
        raise HTTPException(status_code=503, detail="AI services are not ready")
    return {"status": "ready", "database": "ready", "ai": "ready"}


@app.get("/health/ai")
def ai_health_check():
    if not getattr(app.state, "ai_ready", False):
        raise HTTPException(status_code=503, detail="AI services are not ready")
    return {
        "status": "ready",
        "detector": type(app.state.detector).__name__,
        "encoder": type(app.state.encoder).__name__,
        "recognition": type(app.state.recognition_service).__name__,
    }


@app.post("/students/register", response_model=StudentRegistrationResponse)
async def register_student(
    roll_no: str = Form(...),
    name: str = Form(...),
    department: str = Form(...),
    year: str = Form(...),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    consent: bool = Form(False),
):
    if not consent:
        raise HTTPException(422, "Document informed biometric consent before processing enrollment images")
    roll_no = roll_no.strip()
    name = name.strip()
    department = department.strip()
    year = year.strip()

    if not all((roll_no, name, department, year)):
        return StudentRegistrationResponse(
            success=False,
            roll_no=roll_no or None,
            message="All student fields are required",
        )

    if get_student_by_roll_no(db, roll_no) is not None:
        return StudentRegistrationResponse(
            success=False,
            roll_no=roll_no,
            message="A student with this roll number already exists",
        )

    image_bytes = await file.read()
    upload_error = _validate_upload(file, image_bytes)
    if upload_error:
        return StudentRegistrationResponse(
            success=False,
            roll_no=roll_no,
            message=upload_error,
        )

    image = cv2.imdecode(np.frombuffer(image_bytes, dtype=np.uint8), cv2.IMREAD_COLOR)
    if image is None:
        return StudentRegistrationResponse(
            success=False,
            roll_no=roll_no,
            message="Invalid image file",
        )

    try:
        faces = app.state.detector.detect(image)
        valid, message = app.state.validator.validate(faces)
    except Exception as exc:
        raise HTTPException(status_code=422, detail="Unable to process the uploaded face image") from exc

    if not valid:
        return StudentRegistrationResponse(success=False, roll_no=roll_no, message=message)

    try:
        embedding = app.state.encoder.encode(faces[0], image)
        student = create_student(db, roll_no, name, department, year)
        student.consent_recorded_at = now_local()
        db.add(
            FaceEmbedding(
                student_id=student.id,
                embedding=embedding.astype(np.float32).tobytes(),
                created_at=now_local(),
            )
        )
        db.commit()
        with SessionLocal() as gallery_db:
            app.state.recognition_service.load_embeddings(gallery_db)

        return StudentRegistrationResponse(
            success=True,
            student_id=student.id,
            roll_no=student.roll_no,
            name=student.name,
            message="Student registered successfully",
        )
    except IntegrityError:
        db.rollback()
        return StudentRegistrationResponse(
            success=False,
            roll_no=roll_no,
            message="A student with this roll number already exists",
        )
    except Exception:
        db.rollback()
        raise


@app.post("/students/register/multi", response_model=StudentRegistrationResponse)
async def register_student_multi(
    roll_no: str = Form(...),
    name: str = Form(...),
    department: str = Form(...),
    year: str = Form(...),
    files: list[UploadFile] = File(...),
    db: Session = Depends(get_db),
    consent: bool = Form(False),
):
    if not consent:
        raise HTTPException(422, "Document informed biometric consent before processing enrollment images")
    values = [roll_no.strip(), name.strip(), department.strip(), year.strip()]
    if not all(values):
        return StudentRegistrationResponse(success=False, roll_no=roll_no.strip() or None, message="All student fields are required")
    if not 3 <= len(files) <= 8:
        return StudentRegistrationResponse(success=False, roll_no=roll_no.strip(), message="Provide 3 to 8 enrollment images")
    if get_student_by_roll_no(db, roll_no.strip()) is not None:
        return StudentRegistrationResponse(success=False, roll_no=roll_no.strip(), message="A student with this roll number already exists")

    try:
        embeddings = await extract_enrollment_samples(files, app.state)
        student = create_student(db, *values)
        student.consent_recorded_at = now_local()
        for embedding in embeddings:
            db.add(FaceEmbedding(student_id=student.id, embedding=np.asarray(embedding, dtype=np.float32).tobytes(), created_at=now_local()))
        db.commit()
        with SessionLocal() as gallery_db:
            app.state.recognition_service.load_embeddings(gallery_db)
        return StudentRegistrationResponse(
            success=True, student_id=student.id, roll_no=student.roll_no, name=student.name,
            message=f"Student registered with {len(embeddings)} face samples",
        )
    except IntegrityError:
        db.rollback()
        return StudentRegistrationResponse(success=False, roll_no=roll_no.strip(), message="A student with this roll number already exists")
    except ValueError as exc:
        db.rollback()
        raise HTTPException(status_code=422, detail=str(exc)) from exc

@app.post("/students/{student_id}/enroll", response_model=StudentRegistrationResponse)
async def enroll_student_samples(
    student_id: int,
    files: list[UploadFile] = File(...),
    db: Session = Depends(get_db),
    consent: bool = Form(False),
):
    if not consent:
        raise HTTPException(422, "Document informed biometric consent before processing enrollment images")
    student = get_student_by_id(db, student_id)
    if student is None:
        raise HTTPException(status_code=404, detail="Student not found")
    student.consent_recorded_at = now_local()
    if not 3 <= len(files) <= 8:
        raise HTTPException(status_code=422, detail="Provide 3 to 8 enrollment images")

    embeddings = []
    try:
        for file in files:
            image_bytes = await file.read()
            error = _validate_upload(file, image_bytes)
            if error:
                raise HTTPException(status_code=422, detail=error)
            image = cv2.imdecode(np.frombuffer(image_bytes, dtype=np.uint8), cv2.IMREAD_COLOR)
            if image is None:
                raise HTTPException(status_code=422, detail="Invalid image file")
            faces = app.state.detector.detect(image)
            valid, message = app.state.validator.validate(faces)
            if not valid:
                raise HTTPException(status_code=422, detail=message)
            embeddings.append(app.state.encoder.encode(faces[0], image))

        for embedding in embeddings:
            db.add(FaceEmbedding(
                student_id=student.id,
                embedding=np.asarray(embedding, dtype=np.float32).tobytes(),
                created_at=now_local(),
            ))
        db.commit()
        with SessionLocal() as gallery_db:
            app.state.recognition_service.load_embeddings(gallery_db)
        return StudentRegistrationResponse(
            success=True, student_id=student.id, roll_no=student.roll_no,
            name=student.name, message=f"Stored {len(embeddings)} enrollment samples",
        )
    except HTTPException:
        db.rollback()
        raise
    except Exception as exc:
        db.rollback()
        raise HTTPException(status_code=422, detail="Unable to process enrollment images") from exc


@app.get("/students", response_model=list[StudentResponse])
def get_students(db: Session = Depends(get_db)):
    return list_students(db)


@app.get("/students/{student_id}", response_model=StudentResponse)
def get_student(student_id: int, db: Session = Depends(get_db)):
    student = get_student_by_id(db, student_id)
    if student is None:
        raise HTTPException(status_code=404, detail="Student not found")
    return student


@app.delete("/students/{student_id}")
def delete_student(
    student_id: int,
    db: Session = Depends(get_db),
    _: object = Depends(require_admin),
):
    student = get_student_by_id(db, student_id)
    if student is None:
        raise HTTPException(status_code=404, detail="Student not found")

    try:
        student_name = student.name
        student_roll = student.roll_no
        db.delete(student)
        db.commit()
        with SessionLocal() as gallery_db:
            app.state.recognition_service.load_embeddings(gallery_db)
        return {
            "success": True,
            "message": f"Student {student_name} ({student_roll}) was deleted",
        }
    except Exception as exc:
        db.rollback()
        raise HTTPException(status_code=500, detail="Unable to delete student") from exc



@app.get("/students/{student_id}/attendance", response_model=list[AttendanceRecordResponse])
def get_student_attendance_history(student_id: int, db: Session = Depends(get_db)):
    student = get_student_by_id(db, student_id)
    if student is None:
        raise HTTPException(status_code=404, detail="Student not found")

    records = get_student_attendance(db, student_id)
    return [
        AttendanceRecordResponse(
            id=record.id,
            session_id=record.session_id,
            reviewed=bool(record.session_id and db.get(ClassSession, record.session_id).status in {"completed", "reviewed"}),
            student_id=student.id,
            roll_no=student.roll_no,
            name=student.name,
            attendance_date=record.attendance_date,
            marked_at=record.marked_at,
            status=record.status,
        )
        for record in records
    ]


@app.get("/attendance", response_model=list[AttendanceRecordResponse])
def get_attendance(
    attendance_date: date | None = Query(default=None),
    roll_no: str | None = Query(default=None, min_length=1),
    db: Session = Depends(get_db),
):
    records = get_attendance_records(db, attendance_date, roll_no.strip() if roll_no else None)
    return [
        AttendanceRecordResponse(
            id=attendance.id,
            session_id=attendance.session_id,
            reviewed=bool(attendance.session_id and db.get(ClassSession, attendance.session_id).status in {"completed", "reviewed"}),
            student_id=student.id,
            roll_no=student.roll_no,
            name=student.name,
            attendance_date=attendance.attendance_date,
            marked_at=attendance.marked_at,
            status=attendance.status,
        )
        for attendance, student in records
    ]


@app.post("/attendance/mark", response_model=AttendanceResult)
def mark_attendance(
    request: AttendanceMarkRequest,
    db: Session = Depends(get_db),
):
    if os.getenv("APP_ENV", "development").strip().lower() == "production":
        raise HTTPException(status_code=403, detail="Client-supplied embeddings are disabled in production")
    if request.classroom_id is not None and db.get(Classroom, request.classroom_id) is None:
        raise HTTPException(status_code=404, detail="Classroom not found")

    recognition_service = app.state.recognition_service
    try:
        return recognition_service.recognize_and_mark(db, request.embedding, request.classroom_id)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@app.post("/attendance/recognize")
async def recognize_attendance(
    file: UploadFile = File(...),
    classroom_id: int | None = Query(default=None),
    section_id: int | None = Query(default=None),
    db: Session = Depends(get_db),
):
    if _production:
        raise HTTPException(status_code=403, detail="Single-frame demo attendance is disabled in production; use a CCTV session")
    if classroom_id is not None and db.get(Classroom, classroom_id) is None:
        raise HTTPException(status_code=404, detail="Classroom not found")

    image_bytes = await file.read()
    upload_error = _validate_upload(file, image_bytes)
    if upload_error:
        return {"success": False, "message": upload_error}

    image = cv2.imdecode(np.frombuffer(image_bytes, dtype=np.uint8), cv2.IMREAD_COLOR)
    if image is None:
        return {"success": False, "message": "Invalid image file"}

    try:
        faces = app.state.detector.detect(image)
        faces = app.state.detection_gate.filter(faces, image.shape)
    except Exception as exc:
        raise HTTPException(status_code=422, detail="Unable to process the attendance image") from exc

    if not faces:
        return {
            "success": False,
            "message": "No acceptable faces were detected",
            "results": [],
            "detected_count": 0,
            "recognized_count": 0,
        }

    recognition_service = app.state.recognition_service
    has_gallery = bool(recognition_service.matcher.registered_embeddings)

    if not has_gallery:
        results = [
            {
                "recognized": False,
                "student_id": None,
                "roll_no": None,
                "score": 0.0,
                "attendance_marked": False,
                "message": "Face detected (no registered students in database)",
                "bbox": [float(c) for c in getattr(f, "bbox", [])],
            }
            for f in faces
        ]
        return {
            "success": True,
            "message": f"{len(faces)} face(s) detected, but no registered students exist in database gallery yet.",
            "detected_count": len(faces),
            "recognized_count": 0,
            "results": results,
        }

    try:
        embeddings = app.state.encoder.encode_batch(faces, image)
        matches = recognition_service.match_many(embeddings)
        results = []
        for index, (student_match, score) in enumerate(matches):
            box = [float(c) for c in getattr(faces[index], "bbox", [])]
            if student_match is None:
                results.append({
                    "recognized": False,
                    "student_id": None,
                    "roll_no": None,
                    "score": float(score),
                    "attendance_marked": False,
                    "message": "Unknown face",
                    "bbox": box,
                })
                continue
            result = recognition_service.recognize_and_mark(db, embeddings[index], classroom_id)
            result["bbox"] = box
            results.append(result)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    recognized_count = sum(1 for r in results if r.get("recognized"))
    return {
        "success": True,
        "message": f"Processed {len(faces)} face(s): {recognized_count} recognized and marked present.",
        "detected_count": len(faces),
        "recognized_count": recognized_count,
        "results": results,
    }

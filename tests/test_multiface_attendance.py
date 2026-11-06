import asyncio
import io
import os
import cv2
import numpy as np
import pytest
from types import SimpleNamespace
from starlette.datastructures import UploadFile, Headers

from ai.detection.detector import FaceDetector
from ai.embeddings.encoder import FaceEncoder
from ai.validation.detection_quality import FaceDetectionQualityGate
from ai.vision.engine import VisionEngine
from backend.core.database import SessionLocal
from backend.models import Student, FaceEmbedding, Attendance, Classroom
from backend.main import app, recognize_attendance


def test_detection_gate_accepts_multiple_moderate_faces():
    """Ensure faces of size 40-75px are accepted by quality gate for multi-face attendance."""
    gate = FaceDetectionQualityGate(min_confidence=0.5, min_face_size=32)
    faces = [
        SimpleNamespace(det_score=0.9, bbox=[10.0, 10.0, 60.0, 70.0]),  # 50x60px
        SimpleNamespace(det_score=0.88, bbox=[100.0, 20.0, 150.0, 85.0]),  # 50x65px
        SimpleNamespace(det_score=0.92, bbox=[200.0, 15.0, 270.0, 95.0]),  # 70x80px
    ]
    accepted = gate.filter(faces, (480, 640, 3))
    assert len(accepted) == 3, f"Expected all 3 faces to pass, got {len(accepted)}"


def test_multi_face_detection_on_image():
    """Verify detector and quality gate detect more than 1 face on a multi-face frame."""
    img_path = r".venv/Lib/site-packages/insightface/data/images/t1.jpg"
    if not os.path.exists(img_path):
        pytest.skip("InsightFace test image t1.jpg not found in virtual environment")

    img = cv2.imread(img_path)
    assert img is not None
    detector = FaceDetector()
    gate = FaceDetectionQualityGate()
    raw = detector.detect(img)
    filtered = gate.filter(raw, img.shape)

    assert len(raw) > 1, f"Expected more than 1 raw face, got {len(raw)}"
    assert len(filtered) > 1, f"Expected more than 1 filtered face, got {len(filtered)}"
    assert len(filtered) == 6, f"Expected 6 faces on t1.jpg, got {len(filtered)}"


def test_vision_engine_multi_face_tracking_and_embeddings():
    """Verify VisionEngine extracts multiple faces with tracks and embeddings."""
    detector = FaceDetector()
    encoder = FaceEncoder()
    engine = VisionEngine(detector, encoder, min_face_size=32)

    img_path = r".venv/Lib/site-packages/insightface/data/images/t1.jpg"
    if not os.path.exists(img_path):
        pytest.skip("InsightFace test image t1.jpg not found")

    img = cv2.imread(img_path)
    output = engine.process_frame(img)
    assert len(output.faces) >= 2, f"Expected multiple faces, got {len(output.faces)}"
    for face in output.faces:
        assert face.track_id > 0
        assert face.embedding.shape == (512,)
        assert face.bbox.shape == (4,)


def test_recognize_attendance_endpoint_multi_face():
    """Verify recognize_attendance function processes multiple faces and returns bounding boxes."""
    img_path = r".venv/Lib/site-packages/insightface/data/images/t1.jpg"
    if not os.path.exists(img_path):
        pytest.skip("InsightFace test image t1.jpg not found")

    with open(img_path, "rb") as f:
        file_bytes = f.read()

    headers = Headers({"content-type": "image/jpeg"})
    upload = UploadFile(file=io.BytesIO(file_bytes), size=len(file_bytes), filename="t1.jpg", headers=headers)

    # Make sure app.state has models initialized
    if not hasattr(app.state, "detector"):
        app.state.detector = FaceDetector()
        app.state.encoder = FaceEncoder()
        app.state.detection_gate = FaceDetectionQualityGate()
        from backend.services.recognition_service import RecognitionService
        app.state.recognition_service = RecognitionService()

    with SessionLocal() as db:
        app.state.recognition_service.load_embeddings(db)
        data = asyncio.run(recognize_attendance(file=upload, classroom_id=None, section_id=None, db=db))

    assert data["success"] is True
    assert data["detected_count"] >= 2, f"Expected at least 2 detected faces, got {data['detected_count']}"
    assert len(data["results"]) == data["detected_count"]

    # Verify bounding boxes and results
    for r in data["results"]:
        assert "bbox" in r
        assert len(r["bbox"]) == 4
        assert r["bbox"][2] > r["bbox"][0]
        assert r["bbox"][3] > r["bbox"][1]

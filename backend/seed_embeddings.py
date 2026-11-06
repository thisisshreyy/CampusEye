"""Seed face embeddings for demo students from insightface sample image."""
import cv2
import numpy as np
from sqlalchemy import select
from ai.detection.detector import FaceDetector
from ai.embeddings.encoder import FaceEncoder
from backend.core.database import SessionLocal
from backend.models import Student, FaceEmbedding
from backend.core.time import now_local

def seed_demo_embeddings():
    img_path = r'.venv/Lib/site-packages/insightface/data/images/t1.jpg'
    img = cv2.imread(img_path)
    if img is None:
        print("[WARNING] Sample image t1.jpg not found, skipping embedding seed")
        return

    detector = FaceDetector()
    encoder = FaceEncoder()
    faces = detector.detect(img)
    print(f"[INFO] Detected {len(faces)} faces in sample image")
    if len(faces) < 2:
        print("[WARNING] Expected at least 2 faces in sample image")
        return

    with SessionLocal() as db:
        students = db.scalars(select(Student).order_by(Student.id)).all()
        if not students:
            print("[WARNING] No students found in database to attach embeddings")
            return

        # Attach face 0 to first student (Aarav Sharma)
        # Attach face 1 to second student (Ananya Patil)
        assigned = 0
        for idx in range(min(len(faces), len(students), 3)):
            student = students[idx]
            # Check if student already has embeddings
            existing = db.scalars(select(FaceEmbedding).where(FaceEmbedding.student_id == student.id)).first()
            if existing is not None:
                continue
            emb = encoder.encode(faces[idx], img)
            db.add(FaceEmbedding(
                student_id=student.id,
                embedding=emb.astype(np.float32).tobytes(),
                created_at=now_local(),
            ))
            assigned += 1
            print(f"[SUCCESS] Attached sample face {idx} embedding to student: {student.name} ({student.roll_no})")

        db.commit()
        print(f"[SUCCESS] Seeded {assigned} face embedding(s) into database.")

if __name__ == '__main__':
    seed_demo_embeddings()

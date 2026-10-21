import cv2

from ai.capture.webcam import Camera
from ai.detection.detector import FaceDetector
from ai.embeddings.encoder import FaceEncoder

from backend.core.database import SessionLocal
from backend.services.recognition_service import RecognitionService


def main():
    camera = Camera(0)
    detector = FaceDetector()
    encoder = FaceEncoder()

    recognition_service = RecognitionService(threshold=0.45)

    db = SessionLocal()

    # Load registered face embeddings from PostgreSQL once.
    recognition_service.load_embeddings(db)

    print()
    print("=" * 45)
    print("        AI ATTENDANCE SYSTEM")
    print("          LIVE ATTENDANCE")
    print("=" * 45)
    print()
    print("Face recognition started.")
    print("Look at the camera.")
    print("Press Q to quit.")
    print()

    try:
        while True:
            frame = camera.read()

            faces = detector.detect(frame)

            for face in faces:
                embedding = encoder.encode(face, frame)

                result = recognition_service.recognize_and_mark(
                    db,
                    embedding
                )

                x1, y1, x2, y2 = map(
                    int,
                    face.bbox
                )

                if result["recognized"]:
                    name = result["name"]
                    roll_no = result["roll_no"]
                    score = result["score"]

                    if result["attendance_marked"]:
                        status = "Attendance Marked"
                    else:
                        status = "Already Marked"

                    label = f"{name} | {roll_no}"
                    status_label = (
                        f"{status} | Match: {score:.2f}"
                    )

                else:
                    label = "Unknown"
                    status_label = (
                        f"Match: {result['score']:.2f}"
                    )

                # Face bounding box
                cv2.rectangle(
                    frame,
                    (x1, y1),
                    (x2, y2),
                    (255, 255, 255),
                    2
                )

                # Name + roll number
                cv2.putText(
                    frame,
                    label,
                    (x1, max(y1 - 10, 20)),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.6,
                    (255, 255, 255),
                    2
                )

                # Attendance status + confidence
                cv2.putText(
                    frame,
                    status_label,
                    (x1, min(y2 + 25, frame.shape[0] - 10)),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.5,
                    (255, 255, 255),
                    2
                )

            cv2.imshow(
                "AI Attendance System - Live Attendance",
                frame
            )

            if cv2.waitKey(1) & 0xFF == ord("q"):
                break

    finally:
        db.close()
        camera.release()
        cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
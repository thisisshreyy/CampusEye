import cv2
import numpy as np
import time
from pathlib import Path

from ai.capture.webcam import Camera
from ai.detection.detector import FaceDetector
from ai.validation.quality import FaceQualityValidator
from ai.embeddings.encoder import FaceEncoder


class FaceRegistrar:

    def __init__(
        self,
        camera_source=0,
        samples_required=10,
        sample_interval=0.5
    ):
        self.camera = Camera(camera_source)
        self.detector = FaceDetector()
        self.validator = FaceQualityValidator()
        self.encoder = FaceEncoder()

        self.samples_required = samples_required
        self.sample_interval = sample_interval

    def capture_embeddings(self):
        embeddings = []
        last_capture_time = 0

        print("Face registration started.")
        print("Look directly at the camera.")
        print("Keep your face inside the frame.")
        print("Press Q to cancel.")

        while len(embeddings) < self.samples_required:

            frame = self.camera.read()

            faces = self.detector.detect(frame)

            valid, _message = self.validator.validate(faces)

            current_time = time.time()

            if valid and (
                current_time - last_capture_time >= self.sample_interval
            ):
                face = faces[0]

                embedding = self.encoder.encode(face, frame)

                embeddings.append(embedding)
                last_capture_time = current_time

                print(
                    f"Captured sample "
                    f"{len(embeddings)}/{self.samples_required}"
                )

            cv2.imshow("Face Registration", frame)

            if cv2.waitKey(1) & 0xFF == ord("q"):
                break

        self.camera.release()
        cv2.destroyAllWindows()

        if len(embeddings) < self.samples_required:
            return None

        return np.asarray(embeddings, dtype=np.float32)

    def create_reference_embedding(self, embeddings):
        if embeddings is None or len(embeddings) == 0:
            raise ValueError("No embeddings provided")

        reference = np.mean(embeddings, axis=0)

        norm = np.linalg.norm(reference)

        if norm == 0:
            raise ValueError("Invalid reference embedding")

        reference = reference / norm

        return reference

    def save_embedding(self, roll_no, embedding):
        student_folder = Path("data/faces") / roll_no
        student_folder.mkdir(parents=True, exist_ok=True)

        embedding_path = student_folder / "embedding.npy"

        np.save(embedding_path, embedding)

        return embedding_path
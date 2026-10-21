from ai.config import FACE_DETECTION_CONFIDENCE, MIN_FACE_SIZE


class FaceQualityValidator:
    """Validate that an image contains exactly one usable face."""

    def __init__(
        self,
        min_confidence: float = FACE_DETECTION_CONFIDENCE,
        min_face_size: int = MIN_FACE_SIZE,
    ):
        self.min_confidence = min_confidence
        self.min_face_size = min_face_size

    def validate(self, faces):
        if not faces:
            return False, "No face detected"

        if len(faces) > 1:
            return False, "Multiple faces detected. Keep only one face in the frame"

        face = faces[0]
        confidence = float(getattr(face, "det_score", 0.0))
        if confidence < self.min_confidence:
            return False, "Face detection confidence is too low"

        bbox = getattr(face, "bbox", None)
        if bbox is None or len(bbox) != 4:
            return False, "Face bounding box is unavailable"

        x1, y1, x2, y2 = bbox
        width = float(x2 - x1)
        height = float(y2 - y1)
        if width < self.min_face_size or height < self.min_face_size:
            return False, "Face is too small"

        return True, "Face quality is acceptable"

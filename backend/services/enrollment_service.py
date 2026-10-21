"""Shared photo validation for administrator enrollment and student signup."""

import cv2
import numpy as np
from fastapi import HTTPException, UploadFile
from starlette.concurrency import run_in_threadpool

from ai.config import MAX_UPLOAD_SIZE_MB
from ai.validation.enrollment_quality import validate_enrollment_image


def validate_upload(file: UploadFile, image_bytes: bytes) -> str | None:
    """Reject unsupported or oversized uploads before decoding image contents."""
    if not image_bytes:
        return "Image file is empty"
    if len(image_bytes) > MAX_UPLOAD_SIZE_MB * 1024 * 1024:
        return f"Image file is too large ({MAX_UPLOAD_SIZE_MB} MB maximum)"
    if file.content_type and file.content_type not in {"image/jpeg", "image/png", "image/webp"}:
        return "Unsupported image type. Use JPEG, PNG, or WebP"
    return None


def validate_embedding_diversity(embeddings) -> None:
    """Require varied samples rather than duplicate copies of the same pose."""
    if len(embeddings) < 2:
        return
    matrix = np.vstack([np.asarray(item, dtype=np.float32) for item in embeddings])
    similarities = matrix @ matrix.T
    upper = similarities[np.triu_indices(len(matrix), k=1)]
    if upper.size and float(np.max(upper)) >= 0.998:
        raise ValueError("Enrollment samples are too similar; provide different face angles or lighting")


def _encode_sample(state, image_bytes):
    """Apply the configured image, face-count and encoder checks to one sample."""
    image = cv2.imdecode(np.frombuffer(image_bytes, dtype=np.uint8), cv2.IMREAD_COLOR)
    valid, message = validate_enrollment_image(image)
    if not valid:
        raise ValueError(message)
    faces = state.detector.detect(image)
    valid, message = state.validator.validate(faces)
    if not valid:
        raise ValueError(message)
    return state.encoder.encode(faces[0], image)


async def extract_enrollment_samples(files: list[UploadFile], state) -> list:
    """Validate the complete enrollment before any profile or account is saved.

    Upload reads are bounded, and image inference runs outside the event loop.
    A rejected sample identifies its position so the student can replace it.
    """
    if not 3 <= len(files) <= 8:
        raise HTTPException(422, "Provide 3 to 8 enrollment images")
    embeddings = []
    for index, file in enumerate(files, start=1):
        image_bytes = await file.read(MAX_UPLOAD_SIZE_MB * 1024 * 1024 + 1)
        error = validate_upload(file, image_bytes)
        if error:
            raise HTTPException(422, f"Photo {index}: {error}")
        try:
            embeddings.append(await run_in_threadpool(_encode_sample, state, image_bytes))
        except ValueError as exc:
            raise HTTPException(422, f"Photo {index}: {exc}") from exc
    try:
        validate_embedding_diversity(embeddings)
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
    return embeddings

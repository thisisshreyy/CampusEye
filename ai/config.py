import os

from dotenv import load_dotenv

load_dotenv()


def _float_env(name: str, default: float, minimum: float, maximum: float) -> float:
    raw = os.getenv(name, str(default))
    try:
        value = float(raw)
    except ValueError as exc:
        raise RuntimeError(f"{name} must be a number") from exc
    if not minimum <= value <= maximum:
        raise RuntimeError(f"{name} must be between {minimum} and {maximum}")
    return value


def _int_env(name: str, default: int, minimum: int, maximum: int) -> int:
    raw = os.getenv(name, str(default))
    try:
        value = int(raw)
    except ValueError as exc:
        raise RuntimeError(f"{name} must be an integer") from exc
    if not minimum <= value <= maximum:
        raise RuntimeError(f"{name} must be between {minimum} and {maximum}")
    return value


FACE_MATCH_MARGIN = _float_env("FACE_MATCH_MARGIN", 0.08, 0.0, 1.0)
FACE_MATCH_THRESHOLD = _float_env("FACE_MATCH_THRESHOLD", 0.45, 0.0, 1.0)
FACE_DETECTION_CONFIDENCE = _float_env("FACE_DETECTION_CONFIDENCE", 0.5, 0.0, 1.0)
MIN_FACE_SIZE = _int_env("MIN_FACE_SIZE", 32, 16, 4096)
MAX_UPLOAD_SIZE_MB = _int_env("MAX_UPLOAD_SIZE_MB", 10, 1, 100)
CCTV_MAX_DISCONNECT_SECONDS = _int_env("CCTV_MAX_DISCONNECT_SECONDS", 30, 5, 3600)
VISION_DETECTION_INTERVAL_MS = _int_env("VISION_DETECTION_INTERVAL_MS", 100, 33, 2000)
VISION_TILE_WIDTH = _int_env("VISION_TILE_WIDTH", 960, 320, 4096)
VISION_TILE_HEIGHT = _int_env("VISION_TILE_HEIGHT", 540, 240, 4096)
VISION_TILE_OVERLAP_PERCENT = _int_env("VISION_TILE_OVERLAP_PERCENT", 20, 0, 80)
AUTH_TOKEN_TTL_SECONDS = _int_env("AUTH_TOKEN_TTL_SECONDS", 28800, 300, 86400)


def _optional_env(name: str) -> str | None:
    value = os.getenv(name, "").strip()
    return value or None


FACE_DETECTION_MODEL_PATH = _optional_env("FACE_DETECTION_MODEL_PATH")
FACE_RECOGNITION_MODEL_PATH = _optional_env("FACE_RECOGNITION_MODEL_PATH")
FACE_MODEL_PACK = os.getenv("FACE_MODEL_PACK", "buffalo_l").strip() or "buffalo_l"
FACE_DETECTION_MODEL_SHA256 = _optional_env("FACE_DETECTION_MODEL_SHA256")
FACE_RECOGNITION_MODEL_SHA256 = _optional_env("FACE_RECOGNITION_MODEL_SHA256")
APP_ENV = os.getenv("APP_ENV", "development").strip().lower()
AI_EXECUTION_PROVIDERS = [
    value.strip() for value in os.getenv("AI_EXECUTION_PROVIDERS", "CPUExecutionProvider").split(",")
    if value.strip()
]

if APP_ENV == "production":
    if FACE_DETECTION_MODEL_PATH is None or FACE_RECOGNITION_MODEL_PATH is None:
        raise RuntimeError(
            "Production requires FACE_DETECTION_MODEL_PATH and FACE_RECOGNITION_MODEL_PATH"
        )
    if FACE_DETECTION_MODEL_SHA256 is None or FACE_RECOGNITION_MODEL_SHA256 is None:
        raise RuntimeError("Production requires SHA256 hashes for both AI model files")
    for _secret_name in ("ADMIN_API_TOKEN", "AUTH_TOKEN_SECRET"):
        if len(os.getenv(_secret_name, "")) < 24 or "replace-with" in os.getenv(_secret_name, "").lower():
            raise RuntimeError(f"{_secret_name} must be at least 24 characters in production")
    for _secret_name in ("ADMIN_PASSWORD", "ADMIN_REGISTRATION_TOKEN"):
        if os.getenv(_secret_name) and (len(os.environ[_secret_name]) < 24 or "replace-with" in os.environ[_secret_name].lower()):
            raise RuntimeError(f"{_secret_name} must be at least 24 characters when configured in production")

if APP_ENV == "production":
    if not os.getenv("CAMERA_ENCRYPTION_KEYS") or not os.getenv("CAMERA_ALLOWED_NETWORKS"):
        raise RuntimeError("Production requires CAMERA_ENCRYPTION_KEYS and CAMERA_ALLOWED_NETWORKS")
    if os.getenv("MODEL_LICENSE_APPROVED") != "true":
        raise RuntimeError("Verify model weight rights before setting MODEL_LICENSE_APPROVED=true")
    if not all(origin.strip().startswith("https://") for origin in os.getenv("CORS_ORIGINS", "").split(",")):
        raise RuntimeError("Production CORS_ORIGINS must contain HTTPS origins only")

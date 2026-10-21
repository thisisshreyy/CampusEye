from backend.main import _validate_upload


class Upload:
    def __init__(self, content_type):
        self.content_type = content_type


def test_upload_rejects_empty_file():
    assert _validate_upload(Upload("image/jpeg"), b"") == "Image file is empty"


def test_upload_rejects_unsupported_content_type():
    assert (
        _validate_upload(Upload("application/pdf"), b"data")
        == "Unsupported image type. Use JPEG, PNG, or WebP"
    )


def test_upload_accepts_supported_content_type():
    assert _validate_upload(Upload("image/jpeg"), b"data") is None


def test_upload_rejects_oversized_file():
    oversized = b"x" * (10 * 1024 * 1024 + 1)
    assert "too large" in _validate_upload(Upload("image/jpeg"), oversized)

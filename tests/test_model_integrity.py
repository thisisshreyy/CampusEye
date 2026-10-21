import hashlib

import pytest

from ai.model_integrity import verify_sha256


def test_model_checksum_verification(tmp_path):
    model = tmp_path / "model.onnx"
    model.write_bytes(b"campuseye-model")
    digest = hashlib.sha256(b"campuseye-model").hexdigest()
    verify_sha256(model, digest)


def test_model_checksum_rejects_mismatch(tmp_path):
    model = tmp_path / "model.onnx"
    model.write_bytes(b"campuseye-model")
    with pytest.raises(RuntimeError, match="integrity check failed"):
        verify_sha256(model, "0" * 64)

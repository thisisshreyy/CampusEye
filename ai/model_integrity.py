from __future__ import annotations

import hashlib
from pathlib import Path


def verify_sha256(path: str | Path, expected: str) -> None:
    expected = expected.strip().lower()
    if len(expected) != 64 or any(char not in "0123456789abcdef" for char in expected):
        raise RuntimeError("Model SHA256 must be a 64-character hexadecimal string")

    digest = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)

    actual = digest.hexdigest()
    if actual != expected:
        raise RuntimeError(f"Model integrity check failed for {path}")

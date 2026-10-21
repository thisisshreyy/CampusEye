"""Run repeatable detector/embedding benchmarks over representative frames.

This harness measures full-frame detection, overlapping tiled detection, and
tiled detection followed by batch embedding inference. It records warmup-
excluded latency and detection/embedding counts for each frame.
"""

from __future__ import annotations

import argparse
import csv
import time
from functools import partial
from pathlib import Path

import cv2

from ai.detection.detector import FaceDetector
from ai.detection.tiled_detector import TiledFaceDetector
from ai.embeddings.encoder import FaceEncoder


def benchmark(fn, iterations: int, warmup: int = 3) -> tuple[float, int]:
    """Return average milliseconds per iteration and result count."""
    for _ in range(warmup):
        fn()

    start = time.perf_counter()
    result = None
    for _ in range(iterations):
        result = fn()
    elapsed = time.perf_counter() - start

    count = len(result) if result is not None else 0
    return elapsed * 1000.0 / iterations, count


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Benchmark full-frame/tiled detection and batch embeddings."
    )
    parser.add_argument("--frames", required=True, type=Path)
    parser.add_argument("--iterations", type=int, default=20)
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("vision-benchmark.csv"),
    )
    parser.add_argument("--tile-width", type=int, default=960)
    parser.add_argument("--tile-height", type=int, default=540)
    parser.add_argument("--overlap", type=float, default=0.2)
    parser.add_argument("--iou-threshold", type=float, default=0.5)
    args = parser.parse_args()

    if args.iterations < 1:
        raise SystemExit("--iterations must be positive")
    if args.tile_width < 1 or args.tile_height < 1:
        raise SystemExit("--tile-width and --tile-height must be positive")
    if not 0 <= args.overlap < 1:
        raise SystemExit("--overlap must be in [0, 1)")
    if not 0 < args.iou_threshold <= 1:
        raise SystemExit("--iou-threshold must be in (0, 1]")
    if not args.frames.is_dir():
        raise SystemExit(f"Frame directory does not exist: {args.frames}")

    detector = FaceDetector()
    tiled = TiledFaceDetector(
        detector,
        tile_width=args.tile_width,
        tile_height=args.tile_height,
        overlap=args.overlap,
        iou_threshold=args.iou_threshold,
    )
    encoder = FaceEncoder()

    images = sorted(
        path
        for path in args.frames.iterdir()
        if path.suffix.lower() in {".jpg", ".jpeg", ".png", ".webp"}
    )
    if not images:
        raise SystemExit("No supported image frames found")

    rows = []
    for path in images:
        image = cv2.imread(str(path))
        if image is None:
            raise SystemExit(f"Could not read frame: {path}")

        full_ms, full_faces = benchmark(
            partial(detector.detect, image),
            args.iterations,
        )
        tiled_ms, tiled_faces = benchmark(
            partial(tiled.detect, image),
            args.iterations,
        )

        faces = tiled.detect(image)
        if faces:
            embedding_ms, embedding_count = benchmark(
                partial(encoder.encode_batch, faces, image),
                args.iterations,
            )
        else:
            embedding_ms, embedding_count = None, 0

        rows.append(
            {
                "frame": str(path),
                "width": image.shape[1],
                "height": image.shape[0],
                "full_frame_ms": round(full_ms, 3),
                "full_frame_fps": round(1000.0 / full_ms, 3),
                "full_frame_faces": full_faces,
                "tiled_ms": round(tiled_ms, 3),
                "tiled_fps": round(1000.0 / tiled_ms, 3),
                "tiled_faces": tiled_faces,
                "embedding_ms": None if embedding_ms is None else round(embedding_ms, 3),
                "embedding_faces": embedding_count,
                "end_to_end_ms": (
                    None
                    if embedding_ms is None
                    else round(tiled_ms + embedding_ms, 3)
                ),
                "end_to_end_fps": (
                    None
                    if embedding_ms is None
                    else round(1000.0 / (tiled_ms + embedding_ms), 3)
                ),
            }
        )

    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)

    print(f"Wrote {len(rows)} benchmark rows to {args.output}")


if __name__ == "__main__":
    main()

"""Benchmark the CampusEye detector/embedding pipeline on a real frame.

Example:
    python -m benchmarks.vision_pipeline --image path/to/frame.jpg --iterations 30
"""

from __future__ import annotations

import argparse
import time

import cv2

from ai.detection.detector import FaceDetector
from ai.detection.tiled_detector import TiledFaceDetector
from ai.embeddings.encoder import FaceEncoder


def _benchmark(label, fn, iterations):
    for _ in range(3):
        fn()

    start = time.perf_counter()
    result = None
    for _ in range(iterations):
        result = fn()
    elapsed = time.perf_counter() - start
    milliseconds = elapsed * 1000.0 / iterations
    return label, milliseconds, result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--image", required=True)
    parser.add_argument("--iterations", type=int, default=20)
    parser.add_argument("--tile-width", type=int, default=960)
    parser.add_argument("--tile-height", type=int, default=540)
    parser.add_argument("--overlap", type=float, default=0.2)
    args = parser.parse_args()

    if args.iterations < 1:
        raise SystemExit("--iterations must be positive")

    image = cv2.imread(args.image)
    if image is None:
        raise SystemExit(f"Could not read image: {args.image}")

    detector = FaceDetector()
    tiled = TiledFaceDetector(
        detector,
        tile_width=args.tile_width,
        tile_height=args.tile_height,
        overlap=args.overlap,
    )
    encoder = FaceEncoder()

    results = []
    for label, fn in (
        ("full-frame detection", lambda: detector.detect(image)),
        ("tiled detection", lambda: tiled.detect(image)),
    ):
        name, latency, detections = _benchmark(label, fn, args.iterations)
        results.append((name, latency, len(detections)))

    faces = tiled.detect(image)
    if faces:
        name, latency, embeddings = _benchmark(
            "tiled detection + batch embeddings",
            lambda: encoder.encode_batch(faces, image),
            args.iterations,
        )
        results.append((name, latency, len(embeddings)))
    else:
        results.append(("tiled detection + batch embeddings", None, 0))

    print(f"Frame: {image.shape[1]}x{image.shape[0]}")
    print(f"Iterations: {args.iterations}")
    for name, latency, count in results:
        if latency is None:
            print(f"{name}: skipped (no faces detected)")
        else:
            print(f"{name}: {latency:.2f} ms/iteration; faces={count}")


if __name__ == "__main__":
    main()

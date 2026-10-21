# CampusEye Vision Engine

The Vision Engine is split into transport, detection, geometry, tracking, alignment, and embedding stages.

## Runtime path

1. ai.capture acquires BGR frames from a webcam, file, or RTSP CCTV source.
2. FaceDetector performs detection only.
3. TiledFaceDetector optionally runs the detector over overlapping regions.
4. Tile-local bounding boxes and five-point landmarks are mapped back to full-frame coordinates.
5. Global NMS removes duplicate detections created by overlapping regions.
6. IoUTracker assigns stable track IDs between detector frames.
7. FaceEncoder aligns each face from its five landmarks and generates normalized ArcFace embeddings in batch.
8. TemporalConfirmation is available for downstream recognition stability; it does not itself declare identity or attendance.

## CCTV integration

Use an RTSP URL with RTSPCamera. Credentials should come from deployment secrets/configuration, not source control.

## Tiling

Tiling is useful when a single full-frame detector input would make distant faces too small. The current primitive uses configurable overlap and performs cross-tile deduplication in full-frame coordinates.

Tile dimensions, overlap, detection size, and camera optics must be benchmarked on the actual classroom camera geometry.

## Performance benchmark

Run against a representative classroom frame:

    python -m benchmarks.vision_pipeline --image path/to/frame.jpg --iterations 30

Repeat across representative frames containing approximately 25, 50, 75, 100, 125, and 150 visible faces and record detection recall, small-face recall, duplicate rate after global NMS, false positives, end-to-end latency, embedding throughput, FPS, CPU/GPU utilization, and peak memory/VRAM.

No threshold should be declared final from synthetic data alone.

## Recognition boundary

Detection and embedding are intentionally independent from attendance marking. Recognition matching, temporal identity confirmation, classroom sessions, and attendance events belong to the downstream attendance pipeline.

## Model licensing

The public InsightFace pretrained model packages used during development are documented as non-commercial research-only. Production deployment must use separately licensed model weights. Track this requirement in GitHub issue #1 before the production freeze.


## Phase 2 exit checklist

Before freezing this phase, run the full CI suite and a hardware-backed benchmark on the target classroom camera. The benchmark must cover 25, 50, 75, 100, 125, and 150 visible faces and compare full-frame versus tiled detection.

Record the measurements in the project documentation before selecting final thresholds. Do not use the synthetic 100-face regression as a substitute for camera validation.

Production freeze also requires resolving the pretrained model licensing issue tracked in GitHub issue #1.


## Licensing decision

As of September 20, 2026, the official InsightFace model-zoo documentation states that its pretrained models are for non-commercial research only. The official documentation also says users may supply their own licensed ONNX models. Production configuration therefore supports explicit detector and recognition model paths, and `APP_ENV=production` fails startup when those paths are absent. This prevents an accidental production deployment using the research-only default weights.

The project must still obtain/verify the actual licenses for the selected detector and recognition weights before Phase 2 is frozen. The official InsightFace project currently directs users to its licensing contacts for open-source recognition models. See GitHub issue #1.

## Hardware benchmark procedure

Collect representative still frames from the target CCTV installation without storing them in the repository. Use a balanced set around 25, 50, 75, 100, 125, and 150 visible faces, including different seating positions, occlusion levels, lighting conditions, and head poses.

Run:

    python -m benchmarks.vision_suite --frames path/to/frames --iterations 10 --output vision-benchmark.csv

Record the resulting CSV outside Git and use the same frame set for every detector/tile configuration. Compare full-frame and tiled detection for latency and detected-face counts. A benchmark result is not an accuracy measurement unless the frames have an independently verified ground-truth face count/annotation; final recall and false-positive measurements require labeled evaluation data.

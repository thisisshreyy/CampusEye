# CampusEye production CCTV runbook

## Runtime topology

CCTV/IP camera (RTSP) -> CampusEye backend -> overlapping tiled detection -> global NMS -> IoU tracking -> aligned batch embeddings -> temporal confirmation -> PostgreSQL attendance event -> React dashboard.

The browser does not receive the CCTV stream. Camera credentials are sent only to the backend when a session is started and are redacted before persistence/response.

## Before deployment

1. Obtain and verify licenses for the actual detector and recognition ONNX weights. The default InsightFace model packages are non-commercial research-only; do not deploy them commercially without appropriate licensing.
2. Put the licensed ONNX files outside Git.
3. Configure APP_ENV=production.
4. Set FACE_DETECTION_MODEL_PATH and FACE_RECOGNITION_MODEL_PATH to paths visible inside the backend runtime.
5. Set strong POSTGRES_PASSWORD, ADMIN_PASSWORD, ADMIN_API_TOKEN, and AUTH_TOKEN_SECRET.
6. Restrict CORS_ORIGINS to the actual HTTPS frontend origin.
7. Set CCTV vision parameters from hardware benchmark results instead of guessing.
8. Ensure the camera network is reachable from the backend host and RTSP credentials are valid.
9. Confirm the target hardware has enough CPU/GPU capacity for the measured camera resolution and face density.

## Camera/session workflow

1. Create a classroom.
2. Open Mark Attendance.
3. Select the classroom and enter its RTSP URL.
4. Start the CCTV attendance session.
5. The backend opens RTSP, processes frames through overlapping tiles, tracks faces, batches embeddings, and requires temporal confirmation before recognition.
6. A recognized student gets one attendance record for that class session.
7. Unknown faces generate recognition events but do not create attendance.
8. Stop the session at the end of the lecture.

If the API restarts, previously running sessions are reconciled to stopped; no camera worker is silently resumed without an operator starting a new session.

## Production configuration

Minimum:

    APP_ENV=production
    FACE_DETECTION_MODEL_PATH=/models/licensed-detector.onnx
    FACE_RECOGNITION_MODEL_PATH=/models/licensed-recognition.onnx
    AI_EXECUTION_PROVIDERS=CPUExecutionProvider
    FACE_DETECTION_MODEL_SHA256=<64-hex-digest>
    FACE_RECOGNITION_MODEL_SHA256=<64-hex-digest>

Tune:

    FACE_MATCH_THRESHOLD
    FACE_DETECTION_CONFIDENCE
    MIN_FACE_SIZE
    VISION_DETECTION_INTERVAL_MS
    VISION_TILE_WIDTH
    VISION_TILE_HEIGHT
    VISION_TILE_OVERLAP_PERCENT

## Validation

Run backend tests and frontend build in CI. Before declaring the deployment ready, run the hardware benchmark suite against representative CCTV frames at 25, 50, 75, 100, 125, and 150 visible faces and record latency, detection recall, small-face recall, duplicate rate, false positives, embedding throughput, FPS, CPU/GPU utilization, and peak memory/VRAM.

A benchmark with no independent labels is only a latency/count sanity check; it is not an accuracy measurement.

## Failure behavior

- Invalid production model configuration: startup fails.
- Invalid authentication: API returns 401.
- Invalid client-supplied embedding endpoint in production: request is rejected.
- RTSP startup failure: session start returns an error and does not leave a healthy-looking worker.
- RTSP frame loss: bounded reconnect attempts are performed.
- Vision worker exception: the worker logs the exception and closes its camera; the session is marked stopped.
- Duplicate attendance: the database uniqueness constraint plus service-level check prevent duplicate session records.
- API restart: stale running sessions are marked stopped.

## Privacy

Do not commit face images, embeddings, camera credentials, or production secrets. Store only the minimum recognition data needed for attendance. Keep CCTV retention separate from CampusEye's recognition database unless a separate documented retention requirement exists.

# CampusEye production deployment

CampusEye is deployed as a FastAPI backend, PostgreSQL database, and static React/Nginx frontend. CCTV cameras connect to the backend over RTSP; the browser never receives the camera stream.

## Production prerequisites

- Linux server with Docker Engine and Docker Compose v2.
- PostgreSQL storage with regular backups.
- Network reachability from the backend container to each CCTV camera's RTSP address.
- Separately licensed face detection and recognition ONNX weights.
- SHA256 hashes for both model files.
- Strong production secrets: `POSTGRES_PASSWORD`, `ADMIN_PASSWORD`, `ADMIN_API_TOKEN`, and `AUTH_TOKEN_SECRET`.
- HTTPS at the public edge (reverse proxy/load balancer) and a production `CORS_ORIGINS` value.

## Model installation

Place the licensed ONNX files in a host directory mounted read-only at `/models`. Set:

    APP_ENV=production
    FACE_DETECTION_MODEL_PATH=/models/detector.onnx
    FACE_RECOGNITION_MODEL_PATH=/models/recognition.onnx
    FACE_DETECTION_MODEL_SHA256=<64 hex characters>
    FACE_RECOGNITION_MODEL_SHA256=<64 hex characters>

Production startup fails closed when either model path or hash is missing, and the backend verifies the SHA256 digest before loading the models.

Do not deploy the default InsightFace model package as a commercial production model without resolving its model license.

## CPU deployment

Create the environment from `.env.example`, replace every placeholder, and configure the camera/model paths. Then:

    docker compose -f docker-compose.yml -f docker-compose.prod.yml build
    docker compose -f docker-compose.yml -f docker-compose.prod.yml up -d

Check:

    docker compose -f docker-compose.yml -f docker-compose.prod.yml ps
    curl http://127.0.0.1:8080/api/health
    curl http://127.0.0.1:8080/api/health/ready

The database is not published to the host in the production override. The backend is also internal to the Compose network; Nginx exposes the frontend/API entry point.

## NVIDIA GPU deployment

The repository includes `Dockerfile.gpu` and `docker-compose.gpu.yml`. The GPU image uses ONNX Runtime GPU 1.28.0. Configure the host with a supported NVIDIA driver and NVIDIA Container Toolkit, then verify `nvidia-smi` from Docker before starting CampusEye.

Run:

    docker compose -f docker-compose.yml -f docker-compose.prod.yml -f docker-compose.gpu.yml build backend
    docker compose -f docker-compose.yml -f docker-compose.prod.yml -f docker-compose.gpu.yml up -d

The GPU configuration requests all available GPUs and sets execution-provider priority to CUDA followed by CPU. ONNX Runtime documents CUDA execution-provider compatibility and provider priority; benchmark the actual CCTV workload before selecting final hardware.

## CCTV setup

1. Give every classroom camera a stable RTSP URL.
2. Prefer a high-resolution IP camera with enough pixel density on faces at the real mounting distance.
3. Keep camera credentials out of Git and environment files committed to the repository.
4. Create the classroom in the CampusEye console.
5. Start a session with the camera RTSP URL.
6. Verify the worker status changes to live.
7. End the session to finalize absent records.

RTSP streams are read server-side. The frontend does not request camera permissions and does not implement a mobile/browser camera path.

## Enrollment

Register each student with 3–6 images. Each image must contain one clear face. Use modest pose and lighting variation. Every sample is stored as its own normalized embedding; recognition compares against all samples belonging to the student.

## Attendance semantics

A session snapshots the registered student population when it starts. Confirmed recognition creates a `present` record for that session. At session finalization, every expected student without a present record receives an `absent` record. Attendance marking is idempotent.

## Operations

- Monitor `/health/ready` for database and AI readiness.
- Monitor container logs for CCTV reconnects and model initialization failures.
- Back up PostgreSQL before upgrades.
- Rebuild and recreate containers after code changes.
- Keep model files immutable and update their SHA256 configuration whenever weights change.
- Keep production API traffic behind HTTPS.

## Release checklist

- Licensed model weights verified.
- Real CCTV benchmark complete at 25/50/75/100/125/150 faces.
- Detection recall, small-face recall, duplicate rate, false positives, latency, FPS, memory/VRAM recorded.
- Enrollment and recognition validated on representative campus data.
- Duplicate attendance and unknown-face behavior tested.
- RTSP disconnect/reconnect tested.
- PostgreSQL backup/restore tested.
- Production secrets configured outside Git.
- CI green on the exact release commit.
- Health and readiness checks pass after deployment.
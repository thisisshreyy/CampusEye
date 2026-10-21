# CampusEye phase status

**Last engineering pass:** 21 September 2026, 23:15 IST

## Completed in repository

- Foundation/API/database baseline
- PostgreSQL initialization and regression coverage
- Authentication and production request protection
- Hardened bearer-token parsing and unified bearer/legacy admin authentication
- Student enrollment with multi-sample face galleries
- Detection quality gates
- Overlapping tiled face detection and global NMS
- Multi-face tracking
- Temporal recognition confirmation
- Batch face embedding inference
- Vectorized in-memory gallery matching across all enrollment samples
- Thread-safe gallery refresh and complete gallery clearing
- Classroom/session/participant attendance semantics
- RTSP CCTV worker lifecycle and reconnect handling
- Stable first-confirmed identity per CCTV track to prevent intra-track identity switching
- Idempotent session attendance and explicit absent finalization
- Recognition event audit records
- Student, department, classroom and session analytics
- Attendance reporting and CSV export in the frontend
- Production frontend security headers and login rate limiting
- Production Docker Compose override
- Optional NVIDIA GPU Docker image and Compose configuration
- Model path and SHA256 integrity enforcement in production
- Production fail-closed behavior when licensed model paths/hashes are missing
- Campus timezone configuration
- CI configuration and frontend/backend/container build jobs
- Repeatable CCTV benchmark harness

## Current validation split

The implementation work that can be completed without access to the target CCTV installation is the active workstream. We will finish and verify automated/software-only coverage first.

The following are intentionally **pending** until real deployment evidence is available:
- Target-camera RTSP connectivity, reconnect, and shutdown behavior
- 25/50/75/100/125/150-face camera benchmark
- Small-face recall and camera-specific recall
- Duplicate and false-positive rates on representative camera footage
- End-to-end camera latency/FPS and resource utilization
- Target camera/lens/mounting geometry and face pixel density
- Full production smoke test against the actual RTSP installation

## Release gates that require real-world evidence

These cannot be truthfully completed by code changes alone:

1. Obtain and verify the production licenses for the selected detector and recognition weights.
2. Run the benchmark against the target CCTV installation at 25/50/75/100/125/150 faces.
3. Measure recall, small-face recall, duplicate rate, false positives, end-to-end latency, FPS, CPU/GPU utilization, and peak memory/VRAM.
4. Validate the recognition threshold using representative enrolled/unknown faces rather than assuming the current configurable default.
5. Validate the target camera/lens/mounting geometry and determine whether one camera covers the classroom at sufficient face pixel density.
6. Run a full deployment smoke test with the actual RTSP cameras, PostgreSQL data, production secrets, and licensed models.
7. Perform the final torture/regression pass before declaring the release frozen.

The software is therefore **implementation-complete but not evidence-complete** until those hardware/model/deployment gates are executed.

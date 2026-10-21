# CampusEye: CCTV-first architecture, audit and fixes

**Updated:** 21 October 2026  
**Sources:** `AI-Attendance-System-main.zip`, 12-slide `campuseye presentation 1.pptx`, and `CampusEye_Chat_Transcript_and_Progress.docx`.  
**Scope:** Source snapshot and a separately patched review copy, **not** the current GitHub branch. **Overall:** Substantial prototype with important correctness fixes, but **not yet verified for live classroom deployment**.

## 1. What the project actually is

**Production design:** A backend-connected **IP CCTV/RTSP camera is the primary/default attendance source**. **For development and demos only**, the laptop webcam and a phone exposed to Windows through **Phone Link** are browser `getUserMedia` inputs. The team **does not currently have a physical CCTV camera**. The UI already defaulted to its CCTV tab in the original ZIP (`frontend/src/App.jsx:618-624,828-833`). Physical RTSP operation and recognition accuracy are therefore **unverified**, even though the worker is implemented.

```mermaid
flowchart TD
    CCTV[CCTV / RTSP - production target] --> O[Backend OpenCV capture]
    O --> T[Tiled face detection + NMS]
    T --> K[IoU tracking + temporal confirmation]
    K --> M[InsightFace embeddings + cosine matching]
    E[(Enrolled face embeddings)] --> M
    R[Explicit expected class roster] --> G{Matched ID belongs to this session?}
    M --> G
    G -->|Yes| A[Present record + recognition event]
    G -->|No| U[Unknown / unassigned; no attendance]
    A --> DB[(PostgreSQL)]
    DB --> UI[React dashboard / reports]
    LAP[Laptop webcam / Phone Link] --> B[Browser single-frame demo]
    B --> D[Demo attendance endpoint - development only]
```

**Model explanation:** InsightFace provides pretrained detection/recognition components. The project builds its own *pipeline* (tiling, tracking, matching, persistence), not its own trained network. Each sample uses normalized vectors with cosine similarity $s(q,e)=\frac{q\cdot e}{\lVert q\rVert\lVert e\rVert}$; the default threshold is **0.45** (`ai/config.py`). That number is an **uncalibrated matching score, not a probability of correct identity**. The PPT specifically names *RetinaFace*, but the default source uses InsightFace `buffalo_l`; a RetinaFace model is **not explicitly established**.

## 2. Presentation claims versus source

| Requirement | Assessment |
|---|---|
| FastAPI, PostgreSQL, student enrollment, stored embeddings | **Implemented in source** |
| Multi-face tiled detection, tracking, temporal recognition | **Implemented in source; real accuracy unknown** |
| CCTV/RTSP ingestion, session management, preview | **Implemented in source; no camera-backed test yet** |
| CCTV first, laptop and Phone Link for demo | **Matches user-confirmed design**; device workflow requires browser permission |
| Classroom-specific attendees | **Incorrect in original** (all students inserted); **explicit roster added in reviewed copy** |
| Automatic present/absent, duplicate prevention | **Implemented with safeguards in reviewed copy**; still needs PostgreSQL/live tests |
| Teacher approval of uncertain matches | **Missing**, although PPT proposes it |
| Student-specific authenticated dashboard | **Missing** |
| Teacher dashboard and authorization | Admin console exists; **teacher role/RBAC missing** |
| Anti-spoofing and liveness checks | **Missing**, despite architecture slide |
| Real-time reporting | **Partial**: polling and on-demand analytics, not a fully push-updated dashboard |
| React + Tailwind | **React yes; Tailwind no** (custom CSS) |
| Production-ready CCTV scalability | **Not demonstrated**; no actual camera, calibrated accuracy, or full deployment evidence |

## 3. Confirmed defects corrected in the reviewed source

These changes are available in the accompanying **reviewed ZIP and `.patch`**. They do not modify the original uploaded ZIP or the team's GitHub repository.

| Priority | Error / effect | Correction and location |
|---|---|---|
| **P0** | Every registered student became an expected attendee in *every* CCTV session; false absences and out-of-class matches. | `POST /sessions` now **requires a unique, explicit `student_ids` roster**; UI selects it, worker gates recognition by that roster, and attendance service rejects out-of-roster marks. `backend/routes/sessions.py`, `backend/services/cctv_service.py`, `backend/services/attendance_service.py`, `frontend/src/{App.jsx,api.js}`. |
| **P0** | Camera crash, RTSP outage, process shutdown or startup timeout could finalize fake absences. | Separate `stopped` (teacher explicitly finished, uninterrupted), `incomplete` (shutdown/recovered interruption), and `failed` (camera/processing failure). **Only `stopped` finalizes expected absences**. Startup waits for first frame; disconnect deadline defaults to 30 s; failed preview is cleared. `backend/services/cctv_service.py`, `backend/main.py`. |
| **P1** | Nginx explicitly denied the demo/enrollment camera. | `Permissions-Policy: camera=(self)` in `frontend/nginx.conf`. **Remote browser use still requires HTTPS**. |
| **P1** | Concurrent legacy `(student, classroom, day)` marks could duplicate owing to nullable `session_id`. | PostgreSQL migration deduplicates existing legacy classroom/day rows (preferring a present record) and creates the missing partial unique index. **Must be run against a real PostgreSQL test copy before migration**. `backend/init_db.py`. |
| **P1** | Eight valid enrollment photos could exceed Nginx's 10 MiB aggregate request limit. | Increase aggregate to **85 MiB**, retaining per-photo backend limit (10 MiB). `frontend/nginx.conf`. |
| **P1** | Per-track recognition events could grow on every frame; temporal state accumulated for old tracks; concurrent CCTV workers shared model objects. | Record a stable recognition once per active track, prune evicted tracks, serialize CCTV model inference. Improves bounded operation but **may cap aggregate multi-camera throughput**. `backend/services/cctv_service.py`, `ai/vision/{tracker,temporal}.py`. |
| **P1** | Single browser snapshot could mark attendance in production, despite intended CCTV-first policy. | `POST /attendance/recognize` now returns **403 in production**; still allowed in development for demo. `backend/main.py`. |
| **P2** | RTSP URL credentials could appear in API response or capture error message. | Redact userinfo, stream path and query in session response; remove source URL from OpenCV exception text. **DB-stored URL is still plaintext**. `backend/routes/sessions.py`, `ai/capture/opencv.py`. |
| **P2** | `present_today` counted rows instead of distinct students. | Count distinct `student_id`; `backend/services/analytics_service.py`. |
| **P2** | Legacy command-line scripts called `FaceEncoder.encode(face)` without required image. | Supply `frame` in registration/live examples; `ai/capture/register.py`, `scripts/test_live_{recognition,attendance}.py`. |
| **P2** | CCTV VisionEngine default detection gates ignored environment-configurable defaults. | Use `MIN_FACE_SIZE` and `FACE_DETECTION_CONFIDENCE`; `ai/vision/engine.py`. |

**Compatibility note:** The reviewed `POST /sessions` API now requires `student_ids` (breaking change). A session cannot start without an explicitly chosen roster; this prevents accidental campus-wide absence generation. The current roster selector is a **manual interim implementation**, not persistent course enrollment.

## 4. Remaining blockers / work not claimed fixed

1. **P0 · Attendance verification:** Add teacher review/correction and a reliable policy for uncertain, occluded, and missed students. A visually absent face is not necessarily an absent student. **Automatic absence remains risky** without an operational review process. Face spoofing/liveness and best-vs-second-best identity margin are still absent.
2. **P0 · End-to-end CCTV:** Test actual RTSP cameras, reconnection, multiple faces, lighting, far-row resolution, dropped frames, long-running sessions, OpenCV blocking on unreachable streams, and cleanup. The **80-pixel default minimum face dimension** may reject distant faces; tune using labeled footage, not by blindly lowering the identity threshold.
3. **P1 · Class data model:** Replace per-session manual roster selection with persistent **courses, sections, student enrollment, and session timetable**; define whether attendance means per lecture, class, or day. Establish a safe teacher override and audit trail.
4. **P1 · Production deployment/security:** Configure **HTTPS**, production secrets, RTSP credential encryption/rotation, least-privilege camera network access, consent/data retention, role-based access (teacher/student/admin), and database backup/restore. Avoid exposing default-development unauthenticated API publicly. Current production Compose exposes an HTTP frontend on port 8080 and provides no TLS termination itself.
5. **P1 · Real database + concurrent load:** Test PostgreSQL migration on an **isolated copy**, concurrent attendance inserts, class-session racing, multiple camera workers, restart recovery, long-duration memory/DB growth, and container builds. Inference locking protects shared model objects but serializes CCTV inference; throughput is unmeasured.
6. **P2 · PPT/UI scope:** Teacher approval, student portal, liveness, configurable camera registry (the `Camera` model has no complete operational management flow), and realtime reporting need either implementation or a clear **future work** label. Current absence streak counts calendar days and analytics risk percentages lack a definitive academic timetable. Production rights/licenses for chosen InsightFace model weights must also be verified.

## 5. Verification and release procedure

**Performed on reviewed source:** Python source compilation **passed**; TypeScript parser accepted edited `App.jsx` and `api.js`; **100 selected unit tests passed**, including **12 added CCTV safety regression tests** (explicit roster validation, URL redaction, tracker cleanup, failed camera/inference, explicit stop, shutdown). `tests/test_cctv_safety.py` uses mocked camera frames and SQLite for isolation.

**Not performed / not validated:** full CI (InsightFace, ONNX Runtime and test PostgreSQL missing), real PostgreSQL migration/integration tests, React `npm run build` (`npm ci --offline` blocked by uncached packages), Docker deployment, and physical CCTV/Phone Link accuracy. One existing schema test specifically checks PostgreSQL-only indexes and **cannot be validated against the SQLite smoke database**. This is **not** a claim that all production tests pass.

**Next action sequence:** Restore the reviewed patch on a **new git branch**; inspect changes; initialize a disposable PostgreSQL instance with `python -m backend.init_db`; run complete `pytest`, Ruff, frontend `npm ci && npm run build`, Docker/Compose builds; test laptop and Phone Link demos; use a real RTSP source or sample stream to test failure handling; then evaluate labeled multi-student classroom footage and teacher correction before declaring CCTV attendance reliable.

**Decision:** The source is worth developing. The patch closes several high-impact software defects, especially erroneous absences, **but no truthful assessment can call the whole system fully fixed or production-ready until the unverified classroom workflow and hardware tests are completed**.

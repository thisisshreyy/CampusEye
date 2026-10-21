# CampusEye: CCTV-first architecture, audit and fixes

**Updated:** 21 October 2026  
**Sources:** `AI-Attendance-System-main.zip`, 12-slide `campuseye presentation 1.pptx`, and `CampusEye_Chat_Transcript_and_Progress.docx`.  
**Current scope:** This local working tree now includes the implementation pass below. Earlier ZIP/patch findings remain historical context. No commit, push or production deployment was performed. **Overall:** Teacher-reviewed lecture attendance is implemented; classroom reliability and production operation still require external validation.

**Current-pass changes:** CCTV identity candidates never automatically mark presence or absence. Every student requires an explicit teacher decision and reason, followed by lecture approval. Persistent course sections/enrollment/timetables, role-scoped teacher/student accounts, a private student portal, camera management, encrypted RTSP secrets/rotation, camera-network validation, bounded capture/workers/events, consent recording/withdrawal, retention, HTTPS deployment and backup/restore tooling are now implemented. See [operation instructions](deploy/README.md). Existing bearer tokens must be replaced by signing in again. Existing students need documented consent recorded before their embeddings enter recognition. Sessions now require a saved `section_id`; their roster is snapshotted from enrollment.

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
| Teacher approval of uncertain matches | **Implemented:** explicit per-student decisions, reasons, correction history and lecture approval |
| Student-specific authenticated dashboard | **Implemented:** private role-scoped student portal |
| Teacher dashboard and authorization | **Implemented:** teacher account, assigned-section access and review workspace |
| Anti-spoofing and liveness checks | **Future work:** no liveness claim; face evidence cannot finalize attendance |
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

## 4. Current implementation and remaining external work

| Audit item | Implemented in this pass | Still unverified / operator work |
|---|---|---|
| P0 attendance verification | Matches are review evidence only. Pending outcomes, present/absent/excused decisions, teacher reasons, row-locked corrections, audit history and lecture approval. Distinct-person best/runner-up identity margin. | Physical verification/roll call is required; liveness and calibrated score/margin values are future work. |
| P0 CCTV failure handling | FFmpeg 3-second open/read deadlines, existing reconnect deadline/cleanup, 8-hour session bound, 4-worker admission bound, 5,000-event limit, shared detector/encoder locks across CCTV/enrollment/demo. An unreachable synthetic RTSP address failed in 3.01 seconds. | Actual CCTV, reconnection after real outages, multi-face lighting/occlusion/distance, long-running cleanup and throughput. No face-size/identity threshold was blindly lowered. |
| P1 academic model | Persistent course offerings/sections, assigned teachers, enrollment, weekly timetable, historical roster snapshots. Attendance is per lecture; only approved lectures contribute to percentages. Excused/pending outcomes are excluded; streaks count lectures. | Institutional risk thresholds, rescheduling/holiday policies and academic sign-off. Timetables describe meetings; teachers start sessions explicitly. |
| P1 production/security | Authentication in all environments; teacher/student/admin restrictions; private student portal; account revocation; encrypted RTSP URLs and key/device credential rotation; camera CIDR validation; consent/withdrawal; daily event retention; standalone HTTPS proxy stack; unexposed DB/API; non-superuser application role; backup/restore scripts. | Actual secrets/DNS/certificates, camera VLAN/firewall rules, institutional consent/record/backup retention policies, encrypted backup storage and real deployment. Production configuration deliberately requires explicit model-license approval. |
| P1 PostgreSQL/load | Fresh and repeat initialization, missing-column upgrade and duplicate cleanup on disposable restored data, concurrent teacher decisions with audit preservation, concurrent classroom-session admission, backup/restore, non-superuser schema creation, frontend/backend container builds. | Full production-size database clone, sustained multi-camera load/memory growth, restart under live streams and hardware-backed operation. Run one backend process/replica; distributed worker ownership is not implemented. |
| P2 UI/scope | Teacher approval/correction UI, student portal, persistent enrollment/timetable setup, camera registry/rotation, account provisioning/revocation, consent controls and periodic review refresh. | Liveness, push reporting and production scalability are explicitly future work. Exact model weight rights remain an operator verification gate. |

## 5. Verification in this local pass

No automated tests were added or run, as requested. Validation consisted of:

- Python source compilation and Ruff over `backend` and `ai`: passed.
- Frontend production build: passed. Compatible dependency fixes applied; online npm audit reported zero vulnerabilities at verification time.
- Full backend import and OpenAPI generation using the built Python 3.12 container: 40 paths registered; no model startup/download was claimed.
- Frontend and backend container builds: passed. Backend `pip check`: no broken requirements.
- Standalone production Compose configuration and deployment shell syntax: passed. Live TLS issuance/deployment was not performed.
- PostgreSQL 16 disposable databases: fresh/repeated migration, non-superuser role initialization, restored legacy schema with missing columns and duplicate classroom/day records, concurrent teacher decisions and running-session admission: passed. Duplicate cleanup retained presence; review history survived restore/upgrade.
- Camera secret encryption/key rotation recovered the original URL without exposing it. An unreachable documentation-only RTSP source returned after 3.01 seconds; this does not prove real camera reconnection/recognition.

No project database was migrated. Validation databases/container were separate disposable resources. No camera, model accuracy, liveness, sustained load, production network policy, consent compliance or model license is claimed verified. See [deployment and review workflow](deploy/README.md) for configuration and the remaining operational boundaries.

**Decision:** The software now provides a conservative teacher-reviewed attendance workflow. It must not be described as fully validated autonomous CCTV attendance or production-ready until the external classroom, security and operational checks above are completed.

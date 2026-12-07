# CampusEye

**🚀 Live App:** https://campus-eye-iota.vercel.app/  
**API Health:** https://campuseye-api.onrender.com/health/ready

CampusEye is an AI-powered campus attendance system that uses InsightFace for face detection and embeddings, PostgreSQL for persistent student/attendance data, FastAPI for the backend API, and React/Vite for the browser dashboard.

## System architecture

### Production CCTV path

```text
CCTV / RTSP IP camera
        |
        v
   Frame acquisition
        |
        v
 Overlapping FOV tiles
        |
        v
 Multi-face detection
        |
        v
 Global box + landmark mapping / NMS
        |
        v
       Tracking
        |
        v
 Face alignment / preprocessing
        |
        v
 Batch embeddings
        |
        v
 Vector gallery matching
        |
        v
 Temporal confirmation
        |
        v
 Class-session attendance event
        |
        v
 PostgreSQL + React dashboard
```

The browser is not used as the camera. The backend connects directly to the configured CCTV RTSP stream.

## Technology stack

- Python 3.12
- FastAPI + Uvicorn
- InsightFace + ONNX Runtime
- OpenCV + NumPy
- PostgreSQL + psycopg
- SQLAlchemy 2
- Pydantic 2
- React 19 + Vite
- Pytest + GitHub Actions CI

## Features

### AI and attendance

- Guided 3–6 sample student enrollment with per-image face and image-quality checks.
- Batch InsightFace embedding generation with normalized vectors.
- Multi-embedding-per-student recognition gallery.
- Overlapping tiled multi-face detection with global NMS.
- IoU tracking and temporal confirmation before attendance.
- Direct backend RTSP/IP-camera processing; no browser camera path in production.
- Session-aware, idempotent attendance events.
- Bounded RTSP reconnect recovery.
- Unknown-face rejection.
- No registered-student safeguard.
- Duplicate attendance prevention per student per day at both service and database levels.
- Race-safe attendance insertion.

### Student and reporting workflows

- Student registration with roll number, name, department, year, and face image.
- Student directory.
- Individual attendance history.
- Attendance filtering by date and roll number.
- CSV export from the current report view.
- Dashboard statistics for students, today's attendance, coverage, and total records.

### AI analytics and intelligence

- Campus-wide attendance overview and risk distribution.
- Department-level attendance analytics.
- Per-student attendance intelligence with risk classification.
- Recent attendance trend analysis and trend direction.
- Attendance consistency and streak metrics.
- Absence-pattern detection.
- Explainable attendance insights.
- Recovery calculations for 75%, 80%, and 85% attendance targets.

### Administration and configuration

- Admin token-protected data cleanup endpoint.
- Lightweight signed bearer authentication foundation.
- Environment-based configuration for PostgreSQL, authentication, CORS, face threshold, detection confidence, minimum face size, and upload size.
- API health and AI readiness endpoints.
- Automated backend tests and frontend build in GitHub Actions.

## Project structure

```text
ai/
  capture/       Webcam and registration capture helpers
  detection/     InsightFace face detection
  embeddings/    Embedding normalization
  validation/    Face quality validation
  recognition/   Standalone matching utilities
backend/
  core/          Database configuration
  models/        SQLAlchemy models
  routes/        Auth and admin routes
  services/      Student, attendance, matching, recognition, reporting
  init_db.py     Idempotent database initialization
  schemas.py     API schemas
frontend/
  src/           React application and API client
tests/            Backend unit tests
.github/workflows/ci.yml
```

## Setup

### 1. Backend environment

Create a Python virtual environment and activate it:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

Install dependencies:

```powershell
pip install -r requirements.txt
```

Copy the environment template:

```powershell
Copy-Item .env.example .env
```

Update `.env` with your PostgreSQL password and strong admin/auth secrets.

Example configuration:

```dotenv
DATABASE_URL=postgresql+psycopg://postgres:YOUR_PASSWORD@localhost:5432/ai_attendance
FACE_MATCH_THRESHOLD=0.45
FACE_DETECTION_CONFIDENCE=0.5
MIN_FACE_SIZE=80
MAX_UPLOAD_SIZE_MB=10
ADMIN_API_TOKEN=replace-with-a-long-random-value
AUTH_TOKEN_SECRET=replace-with-a-long-random-value
CORS_ORIGINS=http://localhost:5173,http://127.0.0.1:5173,http://localhost:3000,http://127.0.0.1:3000
```

Create the PostgreSQL database if it does not already exist, then initialize tables:

```powershell
python -m backend.init_db
```

Start the API:

```powershell
python -m uvicorn backend.main:app --reload
```

Backend documentation is available at:

- `http://127.0.0.1:8000/docs`
- `http://127.0.0.1:8000/redoc`

### 2. Frontend

From `frontend`:

```powershell
npm install
npm run dev
```

The frontend normally runs at `http://localhost:5173`.

To point it at another backend URL, copy `frontend/.env.example` to `frontend/.env` and set `VITE_API_URL`.

### 3. Verify the system

Backend health:

```text
GET /health
GET /health/ai
```

Run automated tests:

```powershell
pytest -q
```

Build the frontend:

```powershell
cd frontend
npm run build
```

## API endpoints

### Health

- `GET /` - API status and version.
- `GET /health` - backend health.
- `GET /health/ai` - confirms AI services are initialized.

### Authentication

- `POST /auth/login` - configured admin login foundation.
- `GET /auth/me` - validate a signed bearer token.

### Students

- `POST /students/register` - validate image, generate embedding, and create student.
- `GET /students` - list registered students.
- `GET /students/{student_id}` - fetch one student.
- `GET /students/{student_id}/attendance` - fetch one student's attendance history.

### Attendance

- `POST /attendance/recognize` - process a camera/image upload, recognize a student, and mark daily attendance.
- `POST /attendance/mark` - recognize and mark attendance from an existing embedding.
- `GET /attendance` - list attendance records, optionally filtered by date and roll number.

### Admin

- `GET /admin/verify` - verify the configured admin API token.
- `DELETE /admin/students` - clear all students and dependent embeddings/attendance. Use only for controlled admin/demo cleanup.

Admin cleanup and verification use:

```text
X-Admin-Token: <ADMIN_API_TOKEN>
```

## Recognition behavior

The production recognition path is continuous and session-aware:

1. A configured CCTV/IP camera supplies frames to the backend host.
2. The Vision Engine detects and tracks faces across frames.
3. The quality validator rejects zero, multiple, low-confidence, or too-small faces.
4. The embedding is normalized and compared against registered embeddings in PostgreSQL.
3. Faces are aligned, embedded, matched against registered identities, and confirmed temporally.
4. A confirmed identity produces an attendance event for the active class session.
5. Session-aware attendance prevents duplicate events while retaining recognition evidence.

The default similarity threshold is `0.45`. Tune it using real local verification data rather than changing it blindly.

## Security and data handling

- Never commit `.env` or actual credentials.
- Face embeddings are stored as binary data in PostgreSQL.
- Generated local face data should remain outside Git via `.gitignore`.
- Administrative deletion is token-protected.
- The admin UI does not persist its token to local storage.
- For production deployment, replace the lightweight authentication foundation with a full identity/session system and deploy behind HTTPS.

## Demo workflow

1. Start PostgreSQL.
2. Start FastAPI and verify `/health/ai` reports `ready`.
3. Open the React frontend.
4. Register a student with one clear face.
5. Configure the classroom/session and CCTV input.
6. Start the Vision Engine and verify detections, tracking, recognition, and attendance events.
7. Test an unknown face and duplicate attendance handling.
8. Use Reports to inspect the resulting session attendance.

## Docker deployment

A full local deployment stack is included:

```powershell
docker compose up --build
```

This starts PostgreSQL, FastAPI, and the nginx-served React frontend. For a real deployment, replace the example secrets and set the frontend `VITE_API_URL` build argument to the public HTTPS backend URL.

## Current completion state

The software path for direct CCTV attendance is implemented: multi-sample enrollment, overlapping multi-face detection, tracking, batch embeddings, temporal confirmation, class sessions, RTSP workers, authentication, session-aware attendance, analytics, React production build, and Docker deployment scaffolding are present.

The remaining release gates are operational rather than architectural: verify the actual target CCTV hardware with labeled benchmark frames, install/verify separately licensed production model weights, run the full CI/deployment smoke suite, and resolve any hardware-specific performance or stream-recovery findings before final production freeze.

See docs/production-runbook.md for the deployment procedure.

## Production / CCTV deployment

CampusEye is designed for server-side CCTV attendance over RTSP. The browser does not access the camera stream. See docs/deployment.md for production Docker, model integrity, CPU/GPU deployment, enrollment, attendance semantics, and CCTV setup.

Phase 2 benchmark methodology is documented in docs/vision-engine.md. Production face-model licensing remains a release gate tracked in GitHub issue #1.

See docs/phase-status.md for the current release-gate status.

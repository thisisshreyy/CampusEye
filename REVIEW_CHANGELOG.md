# Review branch: CCTV-first correctness fixes (21 October 2026)

This archive is a proposed **reviewed copy** of the supplied code snapshot, not a change to the project owner's GitHub repository. For rationale and release blockers, read `CampusEye_Codebase_Audit_2026-10-21.md` distributed alongside it.

## Intended behavior

- **Primary/production input:** classroom IP CCTV via RTSP, read by the FastAPI backend.
- **Demo only:** browser laptop/Windows Phone Link camera; direct single-frame attendance endpoint is disabled when `APP_ENV=production`.
- Starting a CCTV session **requires** an explicit `student_ids` list of expected participants; the frontend now provides a multi-select roster (Ctrl/Command + click). This is a breaking API change.
- Recognition is restricted to the session roster. A teacher's explicit uninterrupted stop finalizes absence; crashes, backend shutdowns and video interruptions produce `failed` or `incomplete` sessions without fabricating missing-student absences.
- Default disconnect deadline `CCTV_MAX_DISCONNECT_SECONDS=30`; configure for camera/network conditions.

## Before deploying

1. Run PostgreSQL schema initialization on a disposable database copy first: `python -m backend.init_db` after configuring `DATABASE_URL`. The migration installs a uniqueness index and resolves old duplicate classroom/day rows; **back up production data first**.
2. Run `pytest -q`, Ruff, `npm ci && npm run build`, Docker/Compose checks and a real CCTV end-to-end test.
3. Add HTTPS for any remote browser enrollment/demo camera; the included Nginx config listens on HTTP and does **not** provide TLS certificates.
4. Obtain or confirm permission to use deployed face-recognition model weights.
5. Implement teacher review, durable classroom rosters and real camera benchmarks before classroom rollout.

The source was syntax-checked and 100 selected unit tests passed in a limited local environment. A full deployment verification was not possible without PostgreSQL, ONNX/InsightFace and camera hardware.

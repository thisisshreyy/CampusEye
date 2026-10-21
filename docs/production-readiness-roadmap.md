# CampusEye Production Readiness Roadmap

**Target:** CCTV-ready implementation followed by on-site deployment. This roadmap distinguishes code completion from verified operational readiness.

## Status definitions

- `NOT STARTED`: no integrated implementation.
- `IN PROGRESS`: implementation exists but acceptance evidence is incomplete.
- `BLOCKED`: requires hardware, licensed model weights, credentials, or stakeholder decisions.
- `VERIFIED`: acceptance criteria have been demonstrated and recorded.

Never mark a phase verified based only on code presence or mocked tests.

## Phase gates

| Phase | Scope | Exit evidence | Current disposition |
|---|---|---|---|
| 1. Foundation hardening | API/database baseline, CI, repo hygiene | CI green; PostgreSQL integration tests; startup and API smoke checks | Recheck after latest changes |
| 2. Vision Engine | RTSP capture, tiling, detection, dedupe, tracking, alignment, embeddings, temporal primitives | Labeled classroom-frame benchmark; licensed weights; camera recovery test; CI green | In progress; hardware/licensing gates open |
| 3. Enrollment & recognition | Multi-sample guided enrollment, quality checks, per-student embedding gallery, recognition service | Enrollment/recognition integration tests; duplicate/unknown/poor-quality cases; threshold evaluation | Not verified |
| 4. Classroom/session engine | Classroom, scheduled/live sessions, camera mapping, attendance idempotency | Session lifecycle + DB integration tests; duplicate event and timezone cases | Not verified |
| 5. Analytics & reporting | Session-aware summaries, filters, exports | Aggregation correctness tests against PostgreSQL fixtures; export validation | Not verified |
| 6. Security & production hardening | Authentication/RBAC, trusted recognition path, validation, audit logging, secrets | Unauthorized/invalid-request tests; security review; no client-trusted embeddings | Not verified |
| 7. Performance & reliability | Throughput, latency, memory, reconnect/recovery, concurrency | Measurements on target CCTV/GPU; soak/restart/recovery tests | Blocked on target hardware |
| 8. Frontend production system | Responsive admin/session/enrollment/analytics UI | Production build; API integration; loading/error/empty states; accessibility pass | Not verified |
| 9. Deployment | Reproducible containers, configuration, health/readiness, operations | Clean-machine deployment rehearsal; smoke tests; backup/restore and runbook | Not verified |
| 10. Final validation/freeze | End-to-end edge/failure/torture suite | All phase gates satisfied; no open critical/high defects; signed-off deployment checklist | Not started |

## Cross-phase release blockers

1. **Model licensing:** Do not deploy InsightFace's bundled pretrained weights commercially without explicit licensing clearance. Record the selected detector and recognizer, license evidence, model checksums, and configuration.
2. **Target CCTV evidence:** Test with representative, consented/lawfully collected frames from the actual installation. Report recall, false positives, duplicate detections, latency, and throughput; detected-face counts alone are not accuracy metrics.
3. **Recognition threshold:** Do not select a threshold from synthetic fixtures alone. Evaluate false-accept and false-reject behavior on representative enrollment/probe data.
4. **Attendance integrity:** Only the trusted server-side recognition/session path may create attendance. Client-submitted embeddings must not be trusted.
5. **Operational readiness:** Verify camera disconnect/reconnect, backend restart, DB outage, duplicate events, time boundaries, and recovery behavior.

## Required evidence record per phase

For each phase, record: commit SHA; CI run URL/result; test commands/results; PostgreSQL integration result; API/UI/deployment smoke result as applicable; security findings; performance data where applicable; known defects; and explicit blockers/owner.

## Work policy

Implement in small reviewable commits. Keep tests and documentation adjacent to behavior changes. Do not silently waive failed checks. If a dependency requires unavailable hardware, licensing, or secrets, continue with safe code/test work and keep the gate marked blocked until evidence is supplied.

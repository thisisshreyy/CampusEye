# CampusEye final validation checklist

Use this checklist on the actual deployment host before production sign-off.

## Enrollment

- [ ] 3–6 images accepted for a student.
- [ ] Zero-face image rejected.
- [ ] Multi-face image rejected.
- [ ] Low-confidence face rejected.
- [ ] Too-small face rejected.
- [ ] Dark/overexposed image rejected.
- [ ] Blurry image rejected.
- [ ] Duplicate roll number rejected.
- [ ] Gallery contains all accepted samples.
- [ ] Recognition gallery refreshes immediately after enrollment.

## CCTV recognition

- [ ] RTSP connection starts successfully.
- [ ] RTSP credentials are not returned by the API.
- [ ] Camera failure produces a visible session error.
- [ ] Temporary RTSP loss reconnects.
- [ ] Worker exits cleanly on session stop.
- [ ] Worker exits cleanly on API shutdown.
- [ ] 25-face test completed.
- [ ] 50-face test completed.
- [ ] 75-face test completed.
- [ ] 100-face test completed.
- [ ] 125-face test completed.
- [ ] 150-face test completed.
- [ ] Small-face recall measured.
- [ ] Duplicate detection rate measured.
- [ ] False-positive rate measured.
- [ ] End-to-end latency measured.
- [ ] Embedding throughput measured.
- [ ] CPU/GPU utilization measured.
- [ ] Peak memory/VRAM measured.

## Recognition correctness

- [ ] Known student is confirmed only after temporal consistency.
- [ ] Unknown face never creates attendance.
- [ ] One student with multiple enrollment embeddings remains one identity.
- [ ] Track IDs remain stable through ordinary motion.
- [ ] Two nearby faces do not collapse into one track.
- [ ] Duplicate attendance in one session is impossible.
- [ ] Attendance is idempotent under concurrent recognition.
- [ ] Session end creates explicit absences for the expected population.
- [ ] Students enrolled after session start are not marked absent in that session.
- [ ] API restart stops stale sessions instead of silently resuming cameras.

## Security

- [ ] Production requires explicit licensed detector and recognition model paths.
- [ ] Production model SHA-256 hashes are configured and verified.
- [ ] Production secrets are at least 24 characters.
- [ ] Production CORS allowlist is explicit.
- [ ] API authentication is enabled.
- [ ] Authentication tokens expire.
- [ ] Client-supplied embeddings are rejected in production.
- [ ] RTSP credentials are never committed to Git.
- [ ] Production model weights are outside Git and mounted read-only.
- [ ] Frontend security headers are enabled.
- [ ] HTTPS is terminated at the production reverse proxy.

## Deployment

- [ ] PostgreSQL backup/restore procedure tested.
- [ ] Docker images build from a clean checkout.
- [ ] Backend readiness probe passes.
- [ ] Frontend loads through the production reverse proxy.
- [ ] CI is green.
- [ ] API smoke tests pass.
- [ ] Frontend production build passes.
- [ ] No critical/high known defects remain.
- [ ] Licensed model terms are documented with the deployment record.

## Sign-off

Do not call the system production-frozen until every required checkbox above is backed by an observed result or documented operational decision.

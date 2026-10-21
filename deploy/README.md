# CampusEye operation

The application records attendance **per lecture**. Configure a course/section,
its teacher, weekly timetable, enrolled students, and a camera before starting.
Session rosters are snapshots; changing enrollment never rewrites old lectures.
The timetable is descriptive; sessions start explicitly, allowing rescheduled classes.

## Local setup

1. Install dependencies and configure `.env` using `.env.example`.
2. Run `python -m backend.init_db`, then start the backend/frontend.
3. Sign in as the configured environment administrator. In **Courses & Cameras**,
   provision teachers/students, save course offerings/enrollment and cameras.
4. Existing biometric enrollment requires documented consent before matching resumes.
   Record it in **Courses & Cameras**, or withdraw it to delete templates immediately.
5. Teachers see only assigned sections, cameras and lecture records. Students receive
   only their own portal. All application data endpoints require login in development too.
   Previous bearer tokens are invalidated by this authentication format change.

## Attendance review

Camera matches are **identity candidates**, not final attendance or proof of liveness.
Stop the camera, review every student using physical observation/roll call, record a
reason and select present, absent or excused. Approve the lecture after every roster
member has been reviewed. Failed/incomplete sessions may also be reviewed using
independent classroom evidence. Never infer absence from a missing face.

Corrections retain actor, time, reason and previous/new status. Percentages use only
reviewed lectures, exclude excused/pending records, and count late as present.
Streaks count consecutive recorded lectures rather than weekends/calendar days.
Risk thresholds are advisory (75/85 percent), not an institution's academic policy.
Browser single-frame attendance remains a development demo and is disabled in production.
Liveness/anti-spoofing, calibrated recognition accuracy and push-based reporting are
**future work**. Review pages poll; this is not a push-delivery guarantee.

## Production

Use `docker-compose.prod.yml` **alone**, not as an overlay on the development stack:

```sh
docker compose --env-file .env -f docker-compose.prod.yml up -d --build
```

Configure a real DNS name in `CAMPUS_DOMAIN`; make ports 80/443 reachable for Caddy
certificate issuance. Set `CORS_ORIGINS` to the matching HTTPS origin and
`VITE_API_URL=`. Backend and database have no published ports. Choose independent,
random administrator/database/token secrets. Application DB passwords embedded in
DSNs must be URL safe. The application uses a non-superuser PostgreSQL role.
The initialization script runs only for **new** volumes; migrate existing deployments
using a backup and a separately provisioned application-owned database, never by
blindly reusing an old volume with different PostgreSQL users.

Generate `CAMERA_ENCRYPTION_KEYS` with:

```sh
python -c 'from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())'
```

Keep a secure recovery copy of these keys outside the database backup. To rotate,
set `new_key,old_key`, run `python -m backend.init_db` with workers stopped, then remove
the old key only after migration succeeds and older backups have a recovery plan.
Replace camera device passwords in the camera registry as a separate rotation step.
Historical URLs are re-encrypted by the migration and never returned by the registry.

Set `CAMERA_ALLOWED_NETWORKS` to the exact camera subnets (comma-separated CIDRs).
Apply equivalent host/container egress firewall rules to restrict the backend to
those camera IPs/ports and required database access. Application DNS checks do not
replace network isolation. This machine's firewall was not changed by this pass.

Verify rights for the **exact deployed model weights** before setting
`MODEL_LICENSE_APPROVED=true`. The setting records an operator decision; it does not
verify a license. Provide approved model files, paths and hashes as required by the
existing production model loader. No model rights are claimed by this project.

Use one backend process/replica: worker ownership and restart recovery are local to
that process. There is a four-camera admission limit and shared inference lock;
aggregate throughput still requires measurement. RTSP uses FFmpeg with 3-second
open/read deadlines; unsupported timeout backends fail closed. Workers are limited
to eight hours and 5,000 stored events each. No raw video frames are stored on disk.

## Retention and recovery

The production retention service runs daily, deleting recognition evidence older
than `RECOGNITION_EVENT_RETENTION_DAYS` (default 30). It preserves attendance decisions
and their review history. Establish an institutional policy for enrollment templates,
attendance/audit records, consent evidence and backup expiry before deployment.
Do not describe the default event lifetime as legal compliance. Student deletion and
consent withdrawal are explicit administrator actions; withdrawals delete embeddings.
Manual roll-call attendance remains available as the non-biometric alternative.

Create a backup on encrypted storage and restore to an **empty isolated** database:

```sh
sh deploy/backup.sh /secure/backups/campuseye.dump
sh deploy/restore.sh /secure/backups/campuseye.dump 'postgresql://operator@isolated-host/empty_database'
```

Backup files contain personal and biometric data. Restrict operator access and
schedule off-host copies according to the institutional recovery policy. Restore
scripts do not drop/clean a database. Stop workers before migration or key rotation.

## Verification boundary

This pass checks compilation/lint, frontend build, PostgreSQL initialization and
idempotence, concurrent review corrections, authorization checks, backup/restore and
container builds where recorded in the audit. No automated tests were added or run.
Real RTSP camera accuracy, reconnection under actual network failure, far-row faces,
lighting/occlusion/spoofing, sustained multi-camera load, real TLS issuance and
institutional privacy/model-license decisions still require external validation.

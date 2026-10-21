"""Prune transient recognition evidence; academic decisions retain their audit trail.

Run daily with ``python -m backend.retention`` from the backend container. Event
retention does not erase student records or biometric templates: use the explicit
consent-withdrawal/student-deletion workflow for those records.
"""

import os
from datetime import timedelta
from sqlalchemy import delete
from backend.core.database import SessionLocal
from backend.core.time import now_local
from backend.models import RecognitionEvent


def main():
    days = int(os.getenv("RECOGNITION_EVENT_RETENTION_DAYS", "30"))
    if not 1 <= days <= 365:
        raise ValueError("RECOGNITION_EVENT_RETENTION_DAYS must be between 1 and 365")
    with SessionLocal() as db:
        result = db.execute(
            delete(RecognitionEvent).where(
                RecognitionEvent.observed_at < now_local() - timedelta(days=days)
            )
        )
        db.commit()
        print(f"Pruned {result.rowcount} expired recognition events")


if __name__ == "__main__":
    main()

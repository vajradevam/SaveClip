import logging
from datetime import datetime, timezone

from sqlalchemy import select

from worker.config import settings
from worker.db import SessionLocal
from worker.models import Job
from worker.storage import delete_object

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger("cleanup")


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def cleanup_expired_jobs() -> int:
    db = SessionLocal()
    cleaned = 0
    try:
        now = utcnow()
        stmt = select(Job).where(Job.status == "completed").where(Job.expires_at.is_not(None)).where(Job.expires_at < now)
        jobs = db.scalars(stmt).all()
        for job in jobs:
            if job.file_key:
                try:
                    delete_object(job.file_key)
                except Exception:
                    logger.exception("failed to delete object for job %s", job.id)
                    continue
            job.status = "expired"
            job.file_key = None
            job.updated_at = now
            cleaned += 1
        db.commit()
        return cleaned
    finally:
        db.close()


def main() -> None:
    count = cleanup_expired_jobs()
    logger.info("cleanup complete (expired_jobs=%s)", count)


if __name__ == "__main__":
    main()

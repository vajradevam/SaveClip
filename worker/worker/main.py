import json
import logging
import shutil
import time
from pathlib import Path

from redis import Redis

from worker.config import settings
from worker.db import Base, SessionLocal, engine
from worker.downloader import DownloadError, download_video
from worker.models import Job, utcnow

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger("worker")


def get_redis() -> Redis:
    return Redis.from_url(settings.redis_url, decode_responses=True)


def process_job(job_id: str) -> None:
    db = SessionLocal()
    job_dir = Path(settings.download_dir) / job_id
    try:
        job = db.get(Job, job_id)
        if not job:
            logger.warning("job not found: %s", job_id)
            return
        if job.status in {"completed", "expired"}:
            logger.info("job already %s: %s", job.status, job_id)
            return

        job.status = "running"
        job.progress = 1
        job.error_code = None
        job.error_message = None
        job.updated_at = utcnow()
        db.commit()

        file_path, size = download_video(job_id=job.id, url=job.url, format_id=job.requested_format)

        job.status = "completed"
        job.progress = 100
        job.file_key = file_path  # Stage 5: upload to object storage and store object key
        job.file_size = size
        job.updated_at = utcnow()
        db.commit()
        logger.info("job completed: %s (%s bytes)", job.id, size)
    except DownloadError as exc:
        db.rollback()
        job = db.get(Job, job_id)
        if job:
            job.status = "failed"
            job.error_code = exc.code
            job.error_message = exc.message
            job.updated_at = utcnow()
            db.commit()
        logger.warning("job failed (%s): %s", exc.code, job_id)
    except Exception:
        db.rollback()
        job = db.get(Job, job_id)
        if job:
            job.status = "failed"
            job.error_code = "internal_error"
            job.error_message = "Unexpected worker error."
            job.updated_at = utcnow()
            db.commit()
        logger.exception("unexpected error processing job: %s", job_id)
    finally:
        db.close()
        # Keep completed files for now (API serves local path in Stage 5 object-storage pass).
        # Failed job temp dirs are cleaned up.
        job = None
        try:
            db2 = SessionLocal()
            job = db2.get(Job, job_id)
            db2.close()
        except Exception:
            pass
        if job is None or job.status != "completed":
            shutil.rmtree(job_dir, ignore_errors=True)


def main() -> None:
    Base.metadata.create_all(bind=engine)
    redis = get_redis()
    logger.info("worker started (queue=%s)", settings.queue_name)
    while True:
        try:
            item = redis.brpop(settings.queue_name, timeout=5)
            if not item:
                continue
            _, raw = item
            payload = json.loads(raw)
            job_id = payload.get("job_id")
            if not job_id:
                logger.warning("invalid queue payload: %s", raw)
                continue
            process_job(job_id)
        except Exception:
            logger.exception("worker loop error")
            time.sleep(2)


if __name__ == "__main__":
    main()

import hashlib
from datetime import datetime, timedelta, timezone

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.job import Job


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def hash_url(url: str) -> str:
    return hashlib.sha256(url.strip().encode("utf-8")).hexdigest()


def create_job(db: Session, *, url: str, format_id: str, title: str | None = None, client_key: str | None = None) -> Job:
    now = utcnow()
    job = Job(
        url=url,
        url_hash=hash_url(url),
        requested_format=format_id,
        status="queued",
        progress=0,
        title=title,
        client_key=client_key,
        created_at=now,
        updated_at=now,
        expires_at=now + timedelta(hours=settings.job_ttl_hours),
    )
    db.add(job)
    db.commit()
    db.refresh(job)
    return job


def get_job(db: Session, job_id: str) -> Job | None:
    return db.get(Job, job_id)


def get_recent_job_for_url(db: Session, *, url: str, format_id: str) -> Job | None:
    stmt = (
        select(Job)
        .where(Job.url_hash == hash_url(url))
        .where(Job.requested_format == format_id)
        .where(Job.status.in_(["queued", "running", "completed"]))
        .order_by(Job.created_at.desc())
    )
    return db.scalars(stmt).first()


def count_active_jobs_for_client(db: Session, client_key: str) -> int:
    stmt = (
        select(func.count())
        .select_from(Job)
        .where(Job.client_key == client_key)
        .where(Job.status.in_(["queued", "running"]))
    )
    return int(db.scalar(stmt) or 0)

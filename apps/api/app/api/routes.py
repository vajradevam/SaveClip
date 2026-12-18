from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session

from app.core.config import settings
from app.db.session import get_db
from app.schemas.jobs import DownloadRequest, InfoRequest, JobResponse, VideoInfoResponse
from app.services.jobs import count_active_jobs_for_client, create_job, get_job, get_recent_job_for_url
from app.services.queue import enqueue_download
from app.services.rate_limit import RateLimitRule, enforce_active_job_limit, enforce_rate_limit, get_client_ip
from app.services.storage import create_download_url
from app.services.ytdlp import extract_video_info

router = APIRouter(prefix="/api")


def to_job_response(job) -> JobResponse:
    data = JobResponse.model_validate(job)
    if job.status == "completed" and job.file_key:
        try:
            data.download_url = create_download_url(job.file_key)
        except Exception:
            # The job is still completed; the client can retry status fetch.
            data.download_url = None
    return data


@router.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@router.post("/info", response_model=VideoInfoResponse)
def get_info(payload: InfoRequest, request: Request) -> VideoInfoResponse:
    enforce_rate_limit(
        request,
        RateLimitRule("info", settings.rate_limit_info_requests, settings.rate_limit_window_seconds),
    )
    try:
        return extract_video_info(str(payload.url))
    except Exception as exc:  # yt-dlp raises varied exceptions
        raise HTTPException(status_code=400, detail="Could not fetch video info for that URL.") from exc


@router.post("/downloads", response_model=JobResponse, status_code=201)
def create_download(payload: DownloadRequest, request: Request, db: Session = Depends(get_db)) -> JobResponse:
    enforce_rate_limit(
        request,
        RateLimitRule("downloads", settings.rate_limit_download_requests, settings.rate_limit_window_seconds),
    )
    client_key = get_client_ip(request)
    enforce_active_job_limit(request, count_active_jobs_for_client(db, client_key))

    existing = get_recent_job_for_url(db, url=str(payload.url), format_id=payload.format_id)
    if existing and existing.status in {"queued", "running"}:
        return to_job_response(existing)

    job = create_job(
        db,
        url=str(payload.url),
        format_id=payload.format_id,
        title=payload.title,
        client_key=client_key,
    )
    try:
        enqueue_download(job.id)
    except Exception as exc:
        job.status = "failed"
        job.error_code = "queue_error"
        job.error_message = "Could not queue download job."
        db.add(job)
        db.commit()
        db.refresh(job)
        raise HTTPException(status_code=503, detail="Could not queue download job.") from exc
    return to_job_response(job)


@router.get("/downloads/{job_id}", response_model=JobResponse)
def get_download(job_id: str, db: Session = Depends(get_db)) -> JobResponse:
    job = get_job(db, job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found.")
    return to_job_response(job)

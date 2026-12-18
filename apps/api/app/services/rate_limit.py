import time
from dataclasses import dataclass

from fastapi import HTTPException, Request
from redis import Redis

from app.core.config import settings


@dataclass
class RateLimitRule:
    name: str
    limit: int
    window_seconds: int


def get_redis() -> Redis:
    return Redis.from_url(settings.redis_url, decode_responses=True)


def get_client_ip(request: Request) -> str:
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        return forwarded.split(",")[0].strip()
    if request.client and request.client.host:
        return request.client.host
    return "unknown"


def enforce_rate_limit(request: Request, rule: RateLimitRule) -> None:
    ip = get_client_ip(request)
    window = int(time.time() // rule.window_seconds)
    key = f"rl:{rule.name}:{ip}:{window}"
    try:
        client = get_redis()
        count = client.incr(key)
        if count == 1:
            client.expire(key, rule.window_seconds)
    except Exception:
        # If Redis is unavailable, fail open for local/dev but keep the API usable.
        # For strict production, change this to fail closed.
        return

    if count > rule.limit:
        raise HTTPException(status_code=429, detail="Too many requests. Please try again later.")


def enforce_active_job_limit(request: Request, active_jobs: int) -> None:
    # active_jobs is computed by caller from DB.
    if active_jobs >= settings.max_active_jobs_per_ip:
        raise HTTPException(status_code=429, detail="Too many active downloads. Wait for current jobs to finish.")

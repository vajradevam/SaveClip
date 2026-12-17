import json

from redis import Redis

from app.core.config import settings


def get_redis() -> Redis:
    return Redis.from_url(settings.redis_url, decode_responses=True)


def enqueue_download(job_id: str) -> None:
    client = get_redis()
    payload = json.dumps({"job_id": job_id})
    client.lpush(settings.queue_name, payload)

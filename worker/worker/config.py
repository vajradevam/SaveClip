import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    database_url: str = os.getenv("DATABASE_URL", "sqlite+pysqlite:///./app.db")
    redis_url: str = os.getenv("REDIS_URL", "redis://localhost:6379/0")
    queue_name: str = os.getenv("QUEUE_NAME", "downloads")
    download_dir: str = os.getenv("DOWNLOAD_DIR", "/tmp/downloads")
    max_video_duration_seconds: int = int(os.getenv("MAX_VIDEO_DURATION_SECONDS", "3600"))
    max_file_size_mb: int = int(os.getenv("MAX_FILE_SIZE_MB", "1024"))
    ytdlp_bin: str = os.getenv("YTDLP_BIN", "yt-dlp")

    s3_endpoint_url: str = os.getenv("S3_ENDPOINT_URL", "http://localhost:9000")
    s3_access_key: str = os.getenv("S3_ACCESS_KEY", "minioadmin")
    s3_secret_key: str = os.getenv("S3_SECRET_KEY", "minioadmin")
    s3_bucket: str = os.getenv("S3_BUCKET", "downloads")
    s3_region: str = os.getenv("S3_REGION", "us-east-1")
    s3_use_ssl: bool = os.getenv("S3_USE_SSL", "false").lower() == "true"


settings = Settings()

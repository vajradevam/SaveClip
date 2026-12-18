from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Video Downloader API"
    app_env: str = "development"
    database_url: str = "sqlite+pysqlite:///./app.db"
    redis_url: str = "redis://localhost:6379/0"
    queue_name: str = "downloads"
    cors_origins: str = "http://localhost:5173"

    s3_endpoint_url: str = "http://localhost:9000"
    s3_public_endpoint_url: str = "http://localhost:9000"
    s3_access_key: str = "minioadmin"
    s3_secret_key: str = "minioadmin"
    s3_bucket: str = "downloads"
    s3_region: str = "us-east-1"
    s3_use_ssl: bool = False

    max_video_duration_seconds: int = 3600
    max_file_size_mb: int = 1024
    job_ttl_hours: int = 24
    signed_url_ttl_seconds: int = 3600

    rate_limit_window_seconds: int = 60
    rate_limit_info_requests: int = 30
    rate_limit_download_requests: int = 10
    max_active_jobs_per_ip: int = 3

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    @property
    def cors_origins_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


settings = Settings()

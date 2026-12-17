from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Video Downloader API"
    app_env: str = "development"
    database_url: str = "sqlite+pysqlite:///./app.db"
    redis_url: str = "redis://localhost:6379/0"
    queue_name: str = "downloads"
    cors_origins: str = "http://localhost:5173"

    max_video_duration_seconds: int = 3600
    max_file_size_mb: int = 1024
    job_ttl_hours: int = 24
    signed_url_ttl_seconds: int = 3600

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    @property
    def cors_origins_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


settings = Settings()

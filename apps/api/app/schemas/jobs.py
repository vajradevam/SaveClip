from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field, HttpUrl


JobStatus = Literal["queued", "running", "completed", "failed", "expired"]


class InfoRequest(BaseModel):
    url: HttpUrl


class FormatOption(BaseModel):
    format_id: str
    label: str
    ext: str | None = None
    resolution: str | None = None
    filesize: int | None = None
    note: str | None = None


class VideoInfoResponse(BaseModel):
    url: HttpUrl
    title: str
    duration: int | None = None
    thumbnail: str | None = None
    formats: list[FormatOption] = Field(default_factory=list)


class DownloadRequest(BaseModel):
    url: HttpUrl
    format_id: str = Field(default="best", min_length=1, max_length=64)
    title: str | None = Field(default=None, max_length=500)


class JobResponse(BaseModel):
    id: str
    url: str
    requested_format: str
    status: JobStatus
    progress: int = 0
    title: str | None = None
    error_code: str | None = None
    error_message: str | None = None
    file_key: str | None = None
    file_size: int | None = None
    download_url: str | None = None
    created_at: datetime
    updated_at: datetime
    expires_at: datetime | None = None

    model_config = {"from_attributes": True}

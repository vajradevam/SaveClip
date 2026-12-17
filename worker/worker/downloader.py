import os
import subprocess
from pathlib import Path

from worker.config import settings


class DownloadError(Exception):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code
        self.message = message


def download_video(*, job_id: str, url: str, format_id: str) -> tuple[str, int]:
    job_dir = Path(settings.download_dir) / job_id
    job_dir.mkdir(parents=True, exist_ok=True)
    output_template = str(job_dir / "%(title).120s [%(id)s].%(ext)s")

    cmd = [
        settings.ytdlp_bin,
        "--no-playlist",
        "--no-progress",
        "--newline",
        "--restrict-filenames",
        "--format",
        format_id or "best",
        "--output",
        output_template,
        "--max-filesize",
        f"{settings.max_file_size_mb}M",
        url,
    ]

    try:
        proc = subprocess.run(
            cmd,
            check=False,
            capture_output=True,
            text=True,
            timeout=settings.max_video_duration_seconds + 300,
        )
    except subprocess.TimeoutExpired as exc:
        raise DownloadError("timeout", "Download timed out.") from exc

    if proc.returncode != 0:
        stderr = (proc.stderr or "").strip()
        stdout = (proc.stdout or "").strip()
        detail = stderr.splitlines()[-1] if stderr else (stdout.splitlines()[-1] if stdout else "yt-dlp failed.")
        raise DownloadError("download_failed", detail[:500])

    files = [p for p in job_dir.iterdir() if p.is_file()]
    if not files:
        raise DownloadError("missing_output", "Download finished but no file was produced.")

    file_path = max(files, key=lambda p: p.stat().st_mtime)
    size = file_path.stat().st_size
    max_bytes = settings.max_file_size_mb * 1024 * 1024
    if size > max_bytes:
        try:
            file_path.unlink()
        except OSError:
            pass
        raise DownloadError("file_too_large", "Downloaded file exceeded the size limit.")

    return str(file_path), size

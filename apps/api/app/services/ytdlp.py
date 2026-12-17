from typing import Any

from app.schemas.jobs import FormatOption, VideoInfoResponse


def _format_label(fmt: dict[str, Any]) -> str:
    ext = fmt.get("ext") or "file"
    resolution = fmt.get("resolution") or fmt.get("format_note") or "audio/video"
    note = fmt.get("format_note")
    size = fmt.get("filesize") or fmt.get("filesize_approx")
    parts = [str(resolution), str(ext)]
    if note and str(note) not in parts:
        parts.append(str(note))
    if size:
        parts.append(f"~{int(size) // (1024 * 1024)}MB")
    return " / ".join(parts)


def extract_video_info(url: str) -> VideoInfoResponse:
    """Fetch video metadata and available formats using yt-dlp.

    This is a real extraction path for the next stage/runtime. It is isolated here
    so the API layer can be tested and replaced with caching/worker offloading later.
    """
    from yt_dlp import YoutubeDL  # imported lazily so app startup does not require it everywhere

    opts = {
        "quiet": True,
        "no_warnings": True,
        "skip_download": True,
        "noplaylist": True,
    }
    with YoutubeDL(opts) as ydl:
        info = ydl.extract_info(url, download=False)

    formats: list[FormatOption] = []
    seen: set[str] = set()
    for fmt in info.get("formats", []) or []:
        format_id = str(fmt.get("format_id") or "")
        if not format_id or format_id in seen:
            continue
        seen.add(format_id)
        formats.append(
            FormatOption(
                format_id=format_id,
                label=_format_label(fmt),
                ext=fmt.get("ext"),
                resolution=fmt.get("resolution") or fmt.get("format_note"),
                filesize=fmt.get("filesize") or fmt.get("filesize_approx"),
                note=fmt.get("format_note"),
            )
        )

    # Keep response compact for the UI; prefer the most useful formats first.
    formats = formats[-30:]
    if not formats:
        formats = [FormatOption(format_id="best", label="Best available", ext=None, resolution=None)]

    return VideoInfoResponse(
        url=url,
        title=info.get("title") or "Untitled video",
        duration=info.get("duration"),
        thumbnail=info.get("thumbnail"),
        formats=formats,
    )

# SaveClip

SaveClip is a simple web app for downloading videos from a URL. You paste a link, pick a format, and the app prepares the file in the background so you can download it when it is ready.

## What was built

- **Web interface** (`apps/web`): a clean React/Vite UI for submitting a video URL, fetching available formats, starting a download, and checking job status.
- **API service** (`apps/api`): a FastAPI backend that validates requests, fetches video metadata with `yt-dlp`, creates download jobs, and returns job status/download links.
- **Background worker** (`worker`): a Python worker that reads jobs from Redis, downloads the selected format with `yt-dlp`, uploads the finished file to object storage, and updates job progress/state.
- **Storage and job infrastructure** (`infra`): Docker Compose setup for Postgres (job records), Redis (queue/rate limiting), and S3-compatible object storage (LocalStack in local dev) for downloadable files.

## How it works

1. The user enters a video URL in the web UI.
2. The API uses `yt-dlp` to fetch video details and available formats.
3. When the user starts a download, the API creates a job and queues it in Redis.
4. The worker picks up the job, downloads the file, and uploads it to object storage.
5. The UI polls job status until the file is ready, then shows a download link.

## Project structure

```text
apps/
  api/      FastAPI backend
  web/      React frontend
worker/     Background download worker
infra/      Docker Compose and local infrastructure
```

## Running locally

Requirements: Docker and Docker Compose.

```bash
cp .env.example .env
docker compose -f infra/docker-compose.yml up --build -d
```

Then open:

- Web UI: `http://localhost:5173`
- API health check: `http://localhost:8000/api/health`

To stop the project:

```bash
docker compose -f infra/docker-compose.yml down
```

## Notes

- Download processing is asynchronous, so the API stays responsive while files are being prepared.
- Local development uses LocalStack as S3-compatible storage; production should use a real S3/R2 bucket.
- `yt-dlp` may need regular updates because video sites change often.
- Only download content you have the rights to use and follow the relevant platform/hosting rules.

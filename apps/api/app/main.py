from fastapi import FastAPI

app = FastAPI(title="Video Downloader API")


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok"}

import { useEffect, useMemo, useState } from "react";

const API_BASE = import.meta.env.VITE_API_BASE_URL || "http://localhost:8000";

async function api(path, options = {}) {
  const res = await fetch(`${API_BASE}${path}`, {
    headers: { "Content-Type": "application/json", ...(options.headers || {}) },
    ...options,
  });
  const text = await res.text();
  const data = text ? JSON.parse(text) : null;
  if (!res.ok) {
    const message = data?.detail || `Request failed (${res.status})`;
    throw new Error(message);
  }
  return data;
}

function formatDuration(seconds) {
  if (!seconds && seconds !== 0) return "Unknown length";
  const s = Number(seconds);
  const h = Math.floor(s / 3600);
  const m = Math.floor((s % 3600) / 60);
  const sec = s % 60;
  if (h > 0) return `${h}:${String(m).padStart(2, "0")}:${String(sec).padStart(2, "0")}`;
  return `${m}:${String(sec).padStart(2, "0")}`;
}

function formatBytes(bytes) {
  if (!bytes && bytes !== 0) return null;
  const units = ["B", "KB", "MB", "GB"];
  let value = Number(bytes);
  let i = 0;
  while (value >= 1024 && i < units.length - 1) {
    value /= 1024;
    i += 1;
  }
  return `${value.toFixed(value >= 10 || i === 0 ? 0 : 1)} ${units[i]}`;
}

export default function App() {
  const [url, setUrl] = useState("");
  const [info, setInfo] = useState(null);
  const [selectedFormat, setSelectedFormat] = useState("best");
  const [job, setJob] = useState(null);
  const [loadingInfo, setLoadingInfo] = useState(false);
  const [startingDownload, setStartingDownload] = useState(false);
  const [error, setError] = useState("");

  const canFetch = useMemo(() => url.trim().length > 8 && !loadingInfo, [url, loadingInfo]);
  const canDownload = useMemo(
    () => Boolean(info && selectedFormat) && !startingDownload && !["queued", "running"].includes(job?.status),
    [info, selectedFormat, startingDownload, job]
  );

  useEffect(() => {
    if (!job?.id || !["queued", "running"].includes(job.status)) return;
    const timer = setInterval(async () => {
      try {
        const next = await api(`/api/downloads/${job.id}`);
        setJob(next);
      } catch (err) {
        setError(err.message);
      }
    }, 2000);
    return () => clearInterval(timer);
  }, [job?.id, job?.status]);

  async function onFetchInfo(e) {
    e.preventDefault();
    setError("");
    setJob(null);
    setInfo(null);
    setLoadingInfo(true);
    try {
      const data = await api("/api/info", {
        method: "POST",
        body: JSON.stringify({ url: url.trim() }),
      });
      setInfo(data);
      const preferred = data.formats?.[data.formats.length - 1]?.format_id || data.formats?.[0]?.format_id || "best";
      setSelectedFormat(preferred);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoadingInfo(false);
    }
  }

  async function onStartDownload() {
    if (!info) return;
    setError("");
    setStartingDownload(true);
    try {
      const data = await api("/api/downloads", {
        method: "POST",
        body: JSON.stringify({
          url: info.url,
          format_id: selectedFormat,
          title: info.title,
        }),
      });
      setJob(data);
    } catch (err) {
      setError(err.message);
    } finally {
      setStartingDownload(false);
    }
  }

  const statusLabel = {
    queued: "Queued",
    running: "Downloading",
    completed: "Ready",
    failed: "Failed",
    expired: "Expired",
  }[job?.status];

  return (
    <main className="page">
      <div className="card">
        <p className="eyebrow">Simple video downloads</p>
        <h1>Video Downloader</h1>
        <p className="lede">
          Paste a video link, choose a format, and get a temporary download link when it&apos;s ready.
        </p>

        <form className="panel" onSubmit={onFetchInfo}>
          <label htmlFor="url">Video URL</label>
          <div className="row">
            <input
              id="url"
              type="url"
              placeholder="https://www.youtube.com/watch?v=..."
              value={url}
              onChange={(e) => setUrl(e.target.value)}
              required
            />
            <button type="submit" disabled={!canFetch}>
              {loadingInfo ? "Fetching..." : "Fetch video"}
            </button>
          </div>
          <p className="meta">API: {API_BASE}</p>
        </form>

        {error ? <p className="alert error">{error}</p> : null}

        {info ? (
          <section className="result">
            <div className="video-head">
              {info.thumbnail ? <img className="thumb" src={info.thumbnail} alt="" /> : <div className="thumb placeholder" />}
              <div>
                <p className="label">Video</p>
                <h2>{info.title}</h2>
                <p className="meta">{formatDuration(info.duration)}</p>
              </div>
            </div>

            <div className="panel">
              <label htmlFor="format">Format</label>
              <select id="format" value={selectedFormat} onChange={(e) => setSelectedFormat(e.target.value)}>
                {info.formats.map((f) => (
                  <option key={f.format_id} value={f.format_id}>
                    {f.label}
                    {f.filesize ? ` (${formatBytes(f.filesize)})` : ""}
                  </option>
                ))}
              </select>
              <div className="actions">
                <button type="button" onClick={onStartDownload} disabled={!canDownload}>
                  {startingDownload ? "Starting..." : "Prepare download"}
                </button>
                <span className="meta subtle">Files are processed in the background.</span>
              </div>
            </div>
          </section>
        ) : null}

        {job ? (
          <section className="status">
            <div className="status-head">
              <div>
                <p className="label">Job status</p>
                <p className="status-name">{statusLabel || job.status}</p>
              </div>
              <p className="meta">ID: {job.id.slice(0, 8)}</p>
            </div>

            <div className="progress" aria-label="Download progress">
              <div className="progress-bar" style={{ width: `${Math.max(4, job.progress || 0)}%` }} />
            </div>
            <p className="meta">{job.progress || 0}%</p>

            {job.status === "completed" && job.download_url ? (
              <a className="download-link" href={job.download_url} target="_blank" rel="noreferrer">
                Download file
              </a>
            ) : null}

            {job.status === "completed" && !job.download_url ? (
              <p className="alert">Download is ready, but the link could not be generated. Refresh status in a moment.</p>
            ) : null}

            {job.status === "failed" ? (
              <p className="alert error">
                {job.error_message || "The download failed."}
                {job.error_code ? <span className="meta"> ({job.error_code})</span> : null}
              </p>
            ) : null}
          </section>
        ) : null}

        <footer className="footer">
          <p className="meta">Only download content you have the rights to use.</p>
        </footer>
      </div>
    </main>
  );
}

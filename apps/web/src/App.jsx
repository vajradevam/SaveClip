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

const STATUS_LABELS = {
  queued: "Queued",
  running: "Downloading",
  completed: "Ready",
  failed: "Failed",
  expired: "Expired",
};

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

  return (
    <main className="page">
      <div className="container">
        <header className="header">
          <h1>Video downloader</h1>
          <p className="subtitle">Paste a video link, pick a format, and download the file when it is ready.</p>
        </header>

        <section className="panel">
          <form onSubmit={onFetchInfo}>
            <label className="field-label" htmlFor="url">Video URL</label>
            <div className="url-row">
              <input
                id="url"
                className="input"
                type="url"
                placeholder="https://www.youtube.com/watch?v=..."
                value={url}
                onChange={(e) => setUrl(e.target.value)}
                required
              />
              <button className="button" type="submit" disabled={!canFetch}>
                {loadingInfo ? "Fetching..." : "Fetch info"}
              </button>
            </div>
          </form>
        </section>

        {error ? <p className="message message-error" role="alert">{error}</p> : null}

        {info ? (
          <section className="panel">
            <div className="video-summary">
              {info.thumbnail ? (
                <img className="thumbnail" src={info.thumbnail} alt="" />
              ) : (
                <div className="thumbnail thumbnail-empty" aria-hidden="true" />
              )}
              <div className="video-meta">
                <p className="section-label">Video</p>
                <h2 className="video-title">{info.title}</h2>
                <p className="muted">{formatDuration(info.duration)}</p>
              </div>
            </div>

            <div className="format-block">
              <label className="field-label" htmlFor="format">Format</label>
              <select
                id="format"
                className="input"
                value={selectedFormat}
                onChange={(e) => setSelectedFormat(e.target.value)}
              >
                {info.formats.map((f) => (
                  <option key={f.format_id} value={f.format_id}>
                    {f.label}{f.filesize ? ` (${formatBytes(f.filesize)})` : ""}
                  </option>
                ))}
              </select>
              <div className="actions">
                <button className="button" type="button" onClick={onStartDownload} disabled={!canDownload}>
                  {startingDownload ? "Starting..." : "Start download"}
                </button>
                <span className="muted small">The file is prepared in the background.</span>
              </div>
            </div>
          </section>
        ) : null}

        {job ? (
          <section className="panel">
            <div className="status-row">
              <div>
                <p className="section-label">Status</p>
                <p className="status-value">{STATUS_LABELS[job.status] || job.status}</p>
              </div>
              <p className="muted small mono">Job {job.id.slice(0, 8)}</p>
            </div>

            <div className="progress-track" aria-label="Download progress">
              <div className="progress-fill" style={{ width: `${Math.max(job.progress || 0, job.status === "queued" ? 2 : 0)}%` }} />
            </div>
            <p className="muted small">{job.progress || 0}%</p>

            {job.status === "completed" && job.download_url ? (
              <a className="button download-button" href={job.download_url} target="_blank" rel="noreferrer">
                Download file
              </a>
            ) : null}

            {job.status === "completed" && !job.download_url ? (
              <p className="message">The file is ready, but the download link could not be created. Check status again.</p>
            ) : null}

            {job.status === "failed" ? (
              <p className="message message-error" role="alert">
                {job.error_message || "The download failed."}
                {job.error_code ? <span className="muted"> ({job.error_code})</span> : null}
              </p>
            ) : null}
          </section>
        ) : null}

        <footer className="footer">
          <p className="muted small">Only download content you have the rights to use.</p>
          <p className="muted small mono">API: {API_BASE}</p>
        </footer>
      </div>
    </main>
  );
}

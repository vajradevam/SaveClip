const apiBase = import.meta.env.VITE_API_BASE_URL || "http://localhost:8000";

export default function App() {
  return (
    <main className="page">
      <div className="card">
        <p className="eyebrow">Scaffold</p>
        <h1>Video Downloader</h1>
        <p className="lede">
          Paste a video link, choose a format, and download it. The UI and API are
          wired for the next implementation stages.
        </p>
        <div className="panel">
          <label htmlFor="url">Video URL</label>
          <input id="url" type="url" placeholder="https://..." disabled />
          <button type="button" disabled>
            Fetch video
          </button>
          <p className="meta">API: {apiBase}</p>
        </div>
      </div>
    </main>
  );
}

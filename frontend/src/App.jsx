import { useEffect, useRef, useState } from "react";
import axios from "axios";
import ReactMarkdown from "react-markdown";
import {
  Search,
  Upload,
  Sparkles,
  CheckCircle2,
  Loader2,
  FileSpreadsheet,
} from "lucide-react";
import {
  ResponsiveContainer,
  LineChart,
  Line,
  XAxis,
  YAxis,
  Tooltip,
  CartesianGrid,
} from "recharts";

const API_BASE = import.meta.env.VITE_API_URL || "http://127.0.0.1:8000";

const QUICK_PROMPTS = [
  "Find all critical anomalies and explain root causes",
  "Forecast trend direction for key numeric columns",
  "Which columns correlate most strongly with outliers?",
];

export default function App() {
  const fileInputRef = useRef(null);
  const [uploading, setUploading] = useState(false);
  const [analyzing, setAnalyzing] = useState(false);
  const [error, setError] = useState("");
  const [query, setQuery] = useState("");
  const [chartData, setChartData] = useState(null);

  const [files, setFiles] = useState(() => {
    try {
      const saved = localStorage.getItem("anomai_files");
      return saved ? JSON.parse(saved) : [];
    } catch {
      return [];
    }
  });

  const [activeId, setActiveId] = useState(() => {
    return localStorage.getItem("anomai_active_id") || null;
  });

  // Silently wake up the Render free-tier backend as soon as the page loads
  useEffect(() => {
    axios.get(`${API_BASE}/`).catch(() => {});
  }, []);

  useEffect(() => {
    try {
      localStorage.setItem("anomai_files", JSON.stringify(files));
    } catch {
      // Ignore storage quota errors
    }
  }, [files]);

  useEffect(() => {
    if (activeId) {
      localStorage.setItem("anomai_active_id", activeId);
    } else {
      localStorage.removeItem("anomai_active_id");
    }
  }, [activeId]);

  const activeFile = files.find((f) => f.session_id === activeId) || null;

  const loadChart = async (sessionId, column) => {
    try {
      const { data } = await axios.get(
        `${API_BASE}/series/${sessionId}/${encodeURIComponent(column)}`
      );
      setChartData(data);
    } catch {
      setChartData(null);
    }
  };

  const handleFileChange = async (e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setError("");
    setUploading(true);

    try {
      const formData = new FormData();
      formData.append("file", file);
      const { data } = await axios.post(`${API_BASE}/upload`, formData, {
        headers: { "Content-Type": "multipart/form-data" },
      });
      const newEntry = { ...data, analysis: null, lastQuery: "" };
      setFiles((prev) => [newEntry, ...prev]);
      setActiveId(data.session_id);
      setQuery("");
      setChartData(null);
    } catch (err) {
      setError(
        err.response?.data?.detail ||
          "Upload failed. Make sure FastAPI is running on port 8000."
      );
    } finally {
      setUploading(false);
      e.target.value = "";
    }
  };

  const runAnalysis = async (customQuery) => {
    const promptText = (customQuery ?? query).trim();
    if (!activeFile?.session_id || !promptText) return;
    setError("");
    setAnalyzing(true);
    if (customQuery) setQuery(customQuery);

    try {
      const { data } = await axios.post(`${API_BASE}/analyze`, {
        session_id: activeFile.session_id,
        query: promptText,
      });
      setFiles((prev) =>
        prev.map((f) =>
          f.session_id === activeFile.session_id
            ? { ...f, analysis: data, lastQuery: promptText }
            : f
        )
      );
    } catch (err) {
      setError(
        err.response?.data?.detail ||
          "Agent analysis failed. If you restarted the backend, re-upload this sheet."
      );
    } finally {
      setAnalyzing(false);
    }
  };

  const handleClearAll = () => {
    setFiles([]);
    setActiveId(null);
    setChartData(null);
    setQuery("");
    setError("");
    localStorage.removeItem("anomai_files");
    localStorage.removeItem("anomai_active_id");
  };

  const totalAnomalies =
    activeFile?.column_health?.reduce(
      (sum, c) => sum + (c.anomalies_found || 0),
      0
    ) ?? 0;
  const criticalCols =
    activeFile?.column_health?.filter((c) => c.status === "CRITICAL").length ?? 0;

  return (
    <div className="app">
      {/* Top Bar */}
      <header className="topbar">
        <div className="brand">
          <img src="/anomai-logo.svg" alt="AnomAI logo" />
          <span className="brand-name">AnomAI</span>
          {activeFile && (
            <span className="brand-sub">{activeFile.filename}</span>
          )}
        </div>

        <div className="topbar-right">
          <span className="status-pill">
            <span className="status-dot" />
            Gemini Agent · Live
          </span>
          <input
            ref={fileInputRef}
            type="file"
            accept=".xlsx,.xls,.csv"
            hidden
            onChange={handleFileChange}
          />
          <button
            className="btn"
            onClick={() => fileInputRef.current?.click()}
            disabled={uploading}
          >
            {uploading ? (
              <Loader2 size={15} className="spin" />
            ) : (
              <Upload size={15} />
            )}
            {uploading
              ? "Uploading..."
              : files.length > 0
              ? "Add Excel / CSV"
              : "Upload Excel / CSV"}
          </button>
        </div>
      </header>

      {/* Command Bar */}
      <div className="command-wrap">
        <form
          className="command-bar"
          onSubmit={(e) => {
            e.preventDefault();
            runAnalysis();
          }}
        >
          <Search size={17} color="#8B95A8" />
          <input
            type="text"
            placeholder={
              activeFile
                ? `Ask AnomAI about ${activeFile.filename}...`
                : "Upload an Excel or CSV file first to start investigating..."
            }
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            disabled={!activeFile || analyzing}
          />
          <button
            type="submit"
            className="btn btn-primary"
            disabled={!activeFile || analyzing || !query.trim()}
          >
            {analyzing ? (
              <Loader2 size={15} className="spin" />
            ) : (
              <Sparkles size={15} />
            )}
            {analyzing ? "Investigating..." : "Run Agent"}
          </button>
        </form>

        <p
          style={{
            fontSize: "0.75rem",
            color: "#8B95A8",
            textAlign: "center",
            marginTop: "8px",
            marginBottom: activeFile ? "4px" : "0",
          }}
        >
          Backend runs on Render Free — first request after inactivity may take
          ~40s to wake.
        </p>

        {activeFile && (
          <div className="quick-chips">
            {QUICK_PROMPTS.map((p) => (
              <button
                key={p}
                className="chip"
                disabled={analyzing}
                onClick={() => runAnalysis(p)}
              >
                {p}
              </button>
            ))}
          </div>
        )}
      </div>

      {error && <div className="error-banner">{error}</div>}

      {/* Empty State */}
      {!activeFile ? (
        <div
          className="dropzone"
          onClick={() => !uploading && fileInputRef.current?.click()}
        >
          <div className="dropzone-icon">
            {uploading ? (
              <Loader2 size={22} className="spin" />
            ) : (
              <FileSpreadsheet size={22} />
            )}
          </div>
          <h2>
            {uploading
              ? "Scanning spreadsheet for anomalies..."
              : "Drop an Excel or CSV sheet to launch the Anomaly Radar"}
          </h2>
          <p>
            Python handles Isolation Forest, Z-score &amp; trend math locally.
            Gemini orchestrates tools and explains root causes.
          </p>
        </div>
      ) : (
        <div className="workspace">
          {/* Left Multi-File Sidebar */}
          <aside className="sidebar">
            <div className="sidebar-title">
              <span>Uploaded Sheets ({files.length})</span>
              <button
                style={{
                  background: "none",
                  border: "none",
                  color: "#F05023",
                  cursor: "pointer",
                  fontSize: "0.7rem",
                  fontFamily: "var(--font-mono)",
                }}
                onClick={handleClearAll}
              >
                Clear
              </button>
            </div>
            <div className="file-list">
              {files.map((f) => (
                <button
                  key={f.session_id}
                  className={`file-item ${
                    f.session_id === activeId ? "active" : ""
                  }`}
                  onClick={() => {
                    setActiveId(f.session_id);
                    setQuery(f.lastQuery || "");
                    setChartData(null);
                  }}
                >
                  <div className="file-item-name" title={f.filename}>
                    {f.filename}
                  </div>
                  <div className="file-item-meta">
                    {f.schema.row_count.toLocaleString()} rows ·{" "}
                    {f.schema.column_count} cols
                  </div>
                </button>
              ))}
            </div>
          </aside>

          {/* Right Main Workspace */}
          <div>
            {/* Metrics Strip */}
            <div className="metrics-strip">
              <div className="metric">
                <div className="metric-label">Rows Inspected</div>
                <div className="metric-val">
                  {activeFile.schema.row_count.toLocaleString()}
                </div>
              </div>
              <div className="metric">
                <div className="metric-label">Columns</div>
                <div className="metric-val">
                  {activeFile.schema.column_count}
                </div>
              </div>
              <div className="metric">
                <div className="metric-label">Anomalies Flagged</div>
                <div
                  className={`metric-val ${totalAnomalies > 0 ? "danger" : ""}`}
                >
                  {totalAnomalies.toLocaleString()}
                </div>
              </div>
              <div className="metric">
                <div className="metric-label">Critical Columns</div>
                <div
                  className={`metric-val ${criticalCols > 0 ? "danger" : ""}`}
                >
                  {criticalCols}
                </div>
              </div>
            </div>

            {/* Investigation + Anomaly Matrix */}
            <div className="grid-main">
              <section className="panel">
                <div className="panel-header">
                  <span className="panel-title">AI Investigation</span>
                  <span className="panel-meta">
                    {activeFile.analysis
                      ? `${
                          activeFile.analysis.tool_calls?.length || 0
                        } tools executed`
                      : "Waiting for prompt"}
                  </span>
                </div>

                {analyzing && (
                  <div className="tool-log">
                    <div className="tool-step">
                      <Loader2 size={13} color="#F05023" className="spin" />
                      <span>
                        Gemini agent is selecting and running Python tools...
                      </span>
                    </div>
                  </div>
                )}

                {activeFile.analysis?.tool_calls?.length > 0 && (
                  <div className="tool-log">
                    {activeFile.analysis.tool_calls.map((tc, idx) => (
                      <div className="tool-step" key={idx}>
                        <CheckCircle2 size={13} color="#22C55E" />
                        <span className="name">{tc.tool}()</span>
                        <span>→ {JSON.stringify(tc.args)}</span>
                      </div>
                    ))}
                  </div>
                )}

                <div className="answer-text markdown-body">
                  {activeFile.analysis?.answer ? (
                    <ReactMarkdown>{activeFile.analysis.answer}</ReactMarkdown>
                  ) : (
                    "Click any glowing column in the Anomaly Radar Matrix on the right, or enter a question in the command bar above."
                  )}
                </div>
              </section>

              <section className="panel">
                <div className="panel-header">
                  <span className="panel-title">Anomaly Schema Matrix</span>
                  <span className="panel-meta">Click a node to investigate</span>
                </div>

                <div className="matrix-grid">
                  {activeFile.column_health.map((col) => {
                    const statusClass = col.status.toLowerCase();
                    return (
                      <button
                        key={col.column}
                        className={`matrix-node ${statusClass}`}
                        disabled={analyzing}
                        onClick={() => {
                          loadChart(activeFile.session_id, col.column);
                          runAnalysis(
                            `Detect anomalies, forecast trend, and find correlations for column '${col.column}'.`
                          );
                        }}
                      >
                        <div className="node-top">
                          <span className="node-dot" />
                          <span className="node-badge">
                            {col.status === "HEALTHY"
                              ? "OK"
                              : `${col.max_z_score}σ`}
                          </span>
                        </div>
                        <div className="node-name" title={col.column}>
                          {col.column}
                        </div>
                        <div className="node-sub">
                          {col.anomalies_found} outliers ({col.anomaly_rate_pct}
                          %)
                        </div>
                      </button>
                    );
                  })}
                </div>
              </section>
            </div>

            {/* Outlier Timeline Chart */}
            {chartData?.points?.length > 0 && (
              <section className="panel" style={{ marginTop: "16px" }}>
                <div className="panel-header">
                  <span className="panel-title">
                    Outlier Timeline — {chartData.column}
                  </span>
                  <span className="panel-meta">
                    Orange dots = |Z-score| &gt; 3
                  </span>
                </div>
                <div style={{ width: "100%", height: 240 }}>
                  <ResponsiveContainer>
                    <LineChart data={chartData.points}>
                      <CartesianGrid stroke="#1E293B" strokeDasharray="3 3" />
                      <XAxis
                        dataKey="row"
                        stroke="#64748B"
                        tick={{ fontSize: 11, fontFamily: "JetBrains Mono" }}
                      />
                      <YAxis
                        stroke="#64748B"
                        tick={{ fontSize: 11, fontFamily: "JetBrains Mono" }}
                      />
                      <Tooltip
                        contentStyle={{
                          background: "#0F172A",
                          border: "1px solid #222B40",
                          borderRadius: 8,
                          fontSize: 12,
                          fontFamily: "JetBrains Mono",
                        }}
                      />
                      <Line
                        type="monotone"
                        dataKey="value"
                        stroke="#64748B"
                        strokeWidth={1.75}
                        isAnimationActive={false}
                        dot={(props) => {
                          const { cx, cy, payload } = props;
                          if (!payload?.is_anomaly) return null;
                          return (
                            <circle
                              key={`anom-${payload.row}`}
                              cx={cx}
                              cy={cy}
                              r={4.5}
                              fill="#F05023"
                              stroke="#0A0E17"
                              strokeWidth={1.5}
                            />
                          );
                        }}
                        activeDot={{ r: 5, fill: "#F8FAFC" }}
                      />
                    </LineChart>
                  </ResponsiveContainer>
                </div>
              </section>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
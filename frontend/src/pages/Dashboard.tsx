
import { useEffect, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import {
  Activity,
  Eye,
  Layers,
  Radio,
  AlertTriangle,
  MessageSquare,
  ArrowLeft,
  Bell,
  MapPin,
  Search,
} from "lucide-react";
import { apiRequest } from "../services/api";
import type {
  DashboardResponse,
  IndexedFrame,
  SecurityAlert,
  TelemetrySample,
} from "../types";

export default function Dashboard() {
  const { videoId } = useParams<{ videoId: string }>();
  const navigate = useNavigate();

  const [dashboard, setDashboard] = useState<DashboardResponse | null>(null);
  const [frames, setFrames] = useState<IndexedFrame[]>([]);
  const [telemetry, setTelemetry] = useState<TelemetrySample[]>([]);
  const [alerts, setAlerts] = useState<SecurityAlert[]>([]);
  const [frameKeyword, setFrameKeyword] = useState("");
  const [frameStart, setFrameStart] = useState("");
  const [frameEnd, setFrameEnd] = useState("");
  const [framesLoading, setFramesLoading] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!videoId) return;

    async function loadDashboard() {
      setLoading(true);
      setError(null);

      try {
        const [dashboardData, frameData, telemetryData, alertData] =
          await Promise.all([
            apiRequest<DashboardResponse>(`/videos/${videoId}/dashboard/`),
            apiRequest<IndexedFrame[]>(
              `/videos/${videoId}/frames?limit=8`,
            ),
            apiRequest<TelemetrySample[]>(
              `/videos/${videoId}/telemetry?limit=8`,
            ),
            apiRequest<SecurityAlert[]>(
              `/videos/${videoId}/alerts?limit=8`,
            ),
          ]);
        setDashboard(dashboardData);
        setFrames(frameData);
        setTelemetry(telemetryData);
        setAlerts(alertData);
      } catch {
        setError("Unable to load dashboard data. Check that the API is running.");
      } finally {
        setLoading(false);
      }
    }

    loadDashboard();
  }, [videoId]);

  async function searchFrames(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!videoId) return;

    const params = new URLSearchParams();
    if (frameKeyword.trim()) params.set("keyword", frameKeyword.trim());
    if (frameStart) params.set("start_seconds", frameStart);
    if (frameEnd) params.set("end_seconds", frameEnd);

    setFramesLoading(true);
    setError(null);

    try {
      const query = params.size > 0 ? `?${params.toString()}` : "";
      const result = await apiRequest<IndexedFrame[]>(
        `/videos/${videoId}/frames${query}`,
      );
      setFrames(result);
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Unable to search indexed frames.",
      );
    } finally {
      setFramesLoading(false);
    }
  }

  if (loading) {
    return (
      <div className="p-8 text-sm text-muted">
        Loading intelligence data...
      </div>
    );
  }

  if (error || !dashboard) {
    return (
      <div className="p-8 text-sm text-red-700">
        {error ?? "No dashboard data available."}
      </div>
    );
  }

  const { video, statistics } = dashboard;

  const statCards = [
    { label: "TOTAL SCENES", value: statistics.total_scenes, icon: Layers },
    { label: "OBSERVATIONS", value: statistics.total_observations, icon: Eye },
    { label: "DETECTED EVENTS", value: statistics.total_events, icon: Activity },
    {
      label: "LOW CONCERN",
      value: statistics.concern_distribution.low,
      icon: AlertTriangle,
    },
  ];

  return (
    <div className="min-h-screen p-8">
      <div className="mb-8 flex flex-wrap items-start justify-between gap-4">
        <div>
          <p className="mb-2 font-mono text-[10px] tracking-[0.2em] text-olive">
            AEROSCOPE / SURVEILLANCE OVERVIEW
          </p>
          <h1 className="text-3xl font-semibold tracking-tight">
            Intelligence Overview
          </h1>
          <p className="mt-2 text-sm text-muted">
            Processed surveillance data and event intelligence.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-3">
          <button
            onClick={() => navigate("/")}
            className="flex items-center gap-2 border border-[#D8D0B9] bg-paper px-4 py-2.5 text-xs hover:border-olive"
          >
            <ArrowLeft size={15} />
            Video Library
          </button>

          <div className="flex items-center gap-2 border border-[#D8D0B9] bg-paper px-4 py-2">
            <Radio size={15} className="text-olive" />
            <span className="font-mono text-[10px] tracking-wider">
              SYSTEM OPERATIONAL
            </span>
          </div>
        </div>
      </div>

      <section className="mb-6 border border-[#D8D0B9] bg-paper p-5">
        <div className="mb-3 flex items-center justify-between">
          <p className="font-mono text-[10px] tracking-[0.15em] text-muted">
            ACTIVE VIDEO RECORD
          </p>
          <span className="border border-[#A9B59B] bg-[#E8EDDF] px-2 py-1 font-mono text-[9px] text-olive-dark">
            {video.processing_status.toUpperCase()}
          </span>
        </div>

        <h2 className="text-lg font-semibold">{video.filename}</h2>

        <p className="mt-2 max-w-3xl text-sm leading-6 text-[#625F52]">
          {video.video_summary}
        </p>

        <div className="mt-4 flex flex-wrap gap-x-8 gap-y-2 font-mono text-[10px] text-muted">
          <span>VIDEO ID: {video.id.slice(0, 8).toUpperCase()}</span>
          <span>DURATION: {video.duration_seconds.toFixed(2)} SEC</span>
        </div>

        <button
          onClick={() => navigate(`/videos/${videoId}/assistant`)}
          className="mt-5 flex items-center gap-2 bg-olive px-4 py-2.5 text-sm text-white transition-colors hover:bg-olive-dark"
        >
          <MessageSquare size={16} />
          Ask AI about this video
        </button>
      </section>

      <section className="mb-8 grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        {statCards.map((stat) => {
          const Icon = stat.icon;

          return (
            <div
              key={stat.label}
              className="border border-[#D8D0B9] bg-paper p-5"
            >
              <div className="mb-5 flex items-center justify-between">
                <span className="font-mono text-[10px] tracking-wider text-muted">
                  {stat.label}
                </span>
                <Icon size={18} className="text-olive" />
              </div>

              <p className="font-mono text-3xl font-bold tabular-nums">
                {stat.value.toString().padStart(2, "0")}
              </p>
            </div>
          );
        })}
      </section>

      <section className="mb-8 grid grid-cols-1 gap-6 xl:grid-cols-2">
        <div className="border border-[#D8D0B9] bg-paper p-5">
          <div className="mb-4">
            <p className="font-mono text-[10px] tracking-wider text-muted">
              SEARCHABLE KEYFRAMES
            </p>
            <h2 className="mt-1 text-lg font-semibold">Frame Index</h2>
            <p className="mt-1 text-xs leading-5 text-muted">
              One indexed record per analyzed observation; search by visible
              object or video time.
            </p>
          </div>

          <form
            onSubmit={searchFrames}
            className="mb-4 grid grid-cols-1 gap-2 sm:grid-cols-2"
          >
            <input
              value={frameKeyword}
              onChange={(event) => setFrameKeyword(event.target.value)}
              placeholder="Object or activity"
              aria-label="Search frames by object or activity"
              className="border border-[#D8D0B9] bg-[#FAF8F1] px-3 py-2 text-sm outline-none focus:border-olive sm:col-span-2"
            />
            <input
              type="number"
              min="0"
              step="1"
              value={frameStart}
              onChange={(event) => setFrameStart(event.target.value)}
              placeholder="From seconds"
              aria-label="Start time in seconds"
              className="border border-[#D8D0B9] bg-[#FAF8F1] px-3 py-2 text-sm outline-none focus:border-olive"
            />
            <input
              type="number"
              min="0"
              step="1"
              value={frameEnd}
              onChange={(event) => setFrameEnd(event.target.value)}
              placeholder="To seconds"
              aria-label="End time in seconds"
              className="border border-[#D8D0B9] bg-[#FAF8F1] px-3 py-2 text-sm outline-none focus:border-olive"
            />
            <button
              type="submit"
              disabled={framesLoading}
              className="flex items-center justify-center gap-2 bg-olive px-3 py-2 text-sm text-white hover:bg-olive-dark disabled:opacity-60 sm:col-span-2"
            >
              <Search size={14} />
              {framesLoading ? "Searching..." : "Search indexed frames"}
            </button>
          </form>

          <div className="max-h-[26rem] space-y-2 overflow-y-auto">
            {frames.map((frame) => (
              <article
                key={frame.id}
                className="border border-[#E5DFCE] bg-[#FAF8F1] p-3"
              >
                <div className="mb-1 flex items-center justify-between gap-3 font-mono text-[10px] text-muted">
                  <span>
                    FRAME {String(frame.frame_number).padStart(3, "0")} · SCENE{" "}
                    {String(frame.scene_number).padStart(2, "0")}
                  </span>
                  <span>{frame.timestamp}</span>
                </div>
                <p className="text-sm leading-5 text-[#625F52]">
                  {frame.description}
                </p>
                <div className="mt-2 flex flex-wrap gap-1">
                  {frame.entities.map((entity) => (
                    <span
                      key={entity}
                      className="border border-[#D8D0B9] px-2 py-0.5 font-mono text-[9px] text-olive-dark"
                    >
                      {entity}
                    </span>
                  ))}
                </div>
              </article>
            ))}
            {frames.length === 0 && (
              <p className="py-5 text-center text-sm text-muted">
                No indexed frames match this search.
              </p>
            )}
          </div>
        </div>

        <div className="space-y-6">
          <section className="border border-[#D8D0B9] bg-paper p-5">
            <div className="mb-4 flex items-center gap-2">
              <Bell size={16} className="text-[#A45F32]" />
              <div>
                <p className="font-mono text-[10px] tracking-wider text-muted">
                  RULE-BASED TRIAGE
                </p>
                <h2 className="text-lg font-semibold">Security Alerts</h2>
              </div>
            </div>
            <div className="space-y-2">
              {alerts.map((alert) => (
                <article
                  key={alert.id}
                  className="border border-[#E5DFCE] bg-[#FAF8F1] p-3"
                >
                  <div className="mb-1 flex items-center justify-between gap-3">
                    <span className="text-sm font-medium">{alert.alert_type.replaceAll("_", " ")}</span>
                    <span className="font-mono text-[10px] uppercase text-[#963F32]">
                      {alert.severity} · {Math.floor(alert.timestamp_seconds)}s
                    </span>
                  </div>
                  <p className="text-xs leading-5 text-[#625F52]">
                    {alert.message}
                  </p>
                </article>
              ))}
              {alerts.length === 0 && (
                <p className="py-4 text-sm text-muted">
                  No alert rules were triggered for this video.
                </p>
              )}
            </div>
          </section>

          <section className="border border-[#D8D0B9] bg-paper p-5">
            <div className="mb-4 flex items-center gap-2">
              <MapPin size={16} className="text-olive" />
              <div>
                <p className="font-mono text-[10px] tracking-wider text-muted">
                  SIMULATED FLIGHT DATA
                </p>
                <h2 className="text-lg font-semibold">Drone Telemetry</h2>
              </div>
            </div>
            <p className="mb-3 text-xs leading-5 text-muted">
              Illustrative property-local coordinates and altitude, aligned to
              analyzed timestamps; not live GPS.
            </p>
            <div className="space-y-2">
              {telemetry.map((sample) => (
                <div
                  key={`${sample.frame_number}-${sample.timestamp_seconds}`}
                  className="flex flex-wrap items-center justify-between gap-x-3 gap-y-1 border-t border-[#E5DFCE] pt-2 text-xs"
                >
                  <span className="flex items-center gap-2 text-[#625F52]">
                    <span className="font-mono text-[10px] text-muted">
                      {Math.floor(sample.timestamp_seconds)}s
                    </span>
                    <span className="capitalize">{sample.location}</span>
                  </span>
                  <span className="font-mono text-[10px] text-muted">
                    {sample.altitude_m.toFixed(0)}m ALT · ({sample.x_m.toFixed(0)},{" "}
                    {sample.y_m.toFixed(0)})m
                  </span>
                </div>
              ))}
              {telemetry.length === 0 && (
                <p className="py-4 text-sm text-muted">
                  No simulated telemetry samples are available.
                </p>
              )}
            </div>
          </section>
        </div>
      </section>

      <section className="grid grid-cols-1 gap-6 xl:grid-cols-2">
        <div className="border border-[#D8D0B9] bg-paper p-5">
          <div className="mb-5">
            <p className="font-mono text-[10px] tracking-wider text-muted">
              EVENT CLASSIFICATION
            </p>
            <h2 className="mt-1 text-lg font-semibold">
              Detected Categories
            </h2>
          </div>

          <div className="space-y-5">
            {statistics.category_distribution.map((item) => {
              const percentage =
                statistics.total_events > 0
                  ? (item.count / statistics.total_events) * 100
                  : 0;

              return (
                <div key={item.category}>
                  <div className="mb-2 flex justify-between gap-4 text-sm">
                    <span className="capitalize">{item.category}</span>
                    <span className="font-mono text-xs text-muted">
                      {item.count.toString().padStart(2, "0")}
                    </span>
                  </div>

                  <div className="h-2 bg-sand">
                    <div
                      className="h-full bg-olive"
                      style={{ width: `${percentage}%` }}
                    />
                  </div>
                </div>
              );
            })}
          </div>
        </div>

        <div className="border border-[#D8D0B9] bg-paper p-5">
          <div className="mb-5">
            <p className="font-mono text-[10px] tracking-wider text-muted">
              CONCERN ASSESSMENT
            </p>
            <h2 className="mt-1 text-lg font-semibold">
              Concern Distribution
            </h2>
          </div>

          <div className="space-y-4">
            {(
              [
                ["None", statistics.concern_distribution.none, "bg-olive"],
                ["Low", statistics.concern_distribution.low, "bg-signal"],
                ["Moderate", statistics.concern_distribution.moderate, "bg-[#B99A55]"],
                ["High", statistics.concern_distribution.high, "bg-[#A94F3D]"],
              ] as const
            ).map(([label, count, color]) => (
              <div key={label}>
                <div className="mb-2 flex justify-between text-sm">
                  <span>{label} concern</span>
                  <span className="font-mono text-xs text-muted">{count}</span>
                </div>

                <div className="h-2 bg-sand">
                  <div
                    className={`h-full ${color}`}
                    style={{
                      width: `${
                        statistics.total_events > 0
                          ? (count / statistics.total_events) * 100
                          : 0
                      }%`,
                    }}
                  />
                </div>
              </div>
            ))}
          </div>

          <div className="mt-6 border-t border-[#E5DFCE] pt-4">
            <p className="font-mono text-[10px] text-muted">
              TOTAL CLASSIFIED EVENTS
            </p>
            <p className="mt-1 font-mono text-2xl font-bold">
              {statistics.total_events.toString().padStart(2, "0")}
            </p>
          </div>
        </div>
      </section>
    </div>
  );
}

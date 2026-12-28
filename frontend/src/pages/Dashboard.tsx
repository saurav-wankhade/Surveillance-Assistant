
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
} from "lucide-react";
import { apiRequest } from "../services/api";
import type { DashboardResponse } from "../types";

export default function Dashboard() {
  const { videoId } = useParams<{ videoId: string }>();
  const navigate = useNavigate();

  const [dashboard, setDashboard] = useState<DashboardResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!videoId) return;

    async function loadDashboard() {
      setLoading(true);
      setError(null);

      try {
        const data = await apiRequest<DashboardResponse>(
          `/videos/${videoId}/dashboard/`,
        );
        setDashboard(data);
      } catch {
        setError("Unable to load dashboard data. Check that the API is running.");
      } finally {
        setLoading(false);
      }
    }

    loadDashboard();
  }, [videoId]);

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

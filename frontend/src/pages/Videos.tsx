
import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { Upload, Video as VideoIcon, RefreshCw, Clock } from "lucide-react";
import { apiRequest, uploadVideo } from "../services/api";
import type { Video } from "../types";

function readVideoDuration(file: File): Promise<number> {
  const objectUrl = URL.createObjectURL(file);
  const video = document.createElement("video");
  video.preload = "metadata";

  return new Promise((resolve, reject) => {
    const timeoutId = window.setTimeout(() => {
      cleanup();
      reject(new Error("Timed out while reading video metadata."));
    }, 15000);

    function cleanup() {
      window.clearTimeout(timeoutId);
      video.removeEventListener("loadedmetadata", onLoadedMetadata);
      video.removeEventListener("error", onError);
      URL.revokeObjectURL(objectUrl);
    }

    function onLoadedMetadata() {
      const duration = video.duration;
      cleanup();

      if (!Number.isFinite(duration) || duration <= 0) {
        reject(new Error("Unable to read a valid duration from this video."));
        return;
      }

      resolve(duration);
    }

    function onError() {
      cleanup();
      reject(new Error("Your browser could not read this video's metadata."));
    }

    video.addEventListener("loadedmetadata", onLoadedMetadata);
    video.addEventListener("error", onError);
    video.src = objectUrl;
    video.load();
  });
}

export default function Videos() {
  const [videos, setVideos] = useState<Video[]>([]);
  const [loading, setLoading] = useState(true);
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState("");
  const navigate = useNavigate();

  async function loadVideos() {
    try {
      const data = await apiRequest<Video[]>("/videos/");
      setVideos(data);
      setError("");
    } catch {
      setError("Unable to load videos. Check that the API is running.");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadVideos();
  }, []);

  async function handleUpload(
    event: React.ChangeEvent<HTMLInputElement>,
  ) {
    const file = event.target.files?.[0];
    if (!file) return;

    if (!file.name.toLowerCase().endsWith(".mp4")) {
      setError("Only MP4 videos are supported.");
      event.target.value = "";
      return;
    }

    setUploading(true);
    setError("");

    try {
      const durationSeconds = await readVideoDuration(file);
      await uploadVideo(file, durationSeconds);
      await loadVideos();
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Video upload failed.",
      );
    } finally {
      setUploading(false);
      event.target.value = "";
    }
  }

  function statusStyle(status: string) {
    if (status === "completed") {
      return "bg-olive/10 text-olive-dark";
    }
    if (status === "failed") {
      return "bg-red-100 text-red-700";
    }
    return "bg-signal/10 text-signal";
  }

  return (
    <div className="min-h-screen p-8 lg:p-10">
      <div className="mx-auto max-w-7xl">
        <div className="mb-10 flex flex-wrap items-center justify-between gap-5">
          <div>
            <p className="mb-2 font-mono text-xs uppercase tracking-[0.2em] text-olive">
              Surveillance Intelligence / Archive
            </p>
            <h1 className="text-3xl font-semibold text-ink">
              Video Library
            </h1>
            <p className="mt-2 text-sm text-muted">
              Upload and investigate surveillance footage.
            </p>
          </div>

          <label className={`flex cursor-pointer items-center gap-2 rounded-lg bg-olive px-5 py-3 text-sm font-medium text-white transition hover:bg-olive-dark ${uploading ? "pointer-events-none opacity-60" : ""}`}>
            {uploading ? (
              <RefreshCw size={17} className="animate-spin" />
            ) : (
              <Upload size={17} />
            )}
            {uploading ? "Uploading..." : "Upload Video"}
            <input
              type="file"
              accept=".mp4,video/mp4"
              className="hidden"
              disabled={uploading}
              onChange={handleUpload}
            />
          </label>
        </div>

        {error && (
          <div className="mb-6 rounded-lg border border-red-200 bg-red-50 p-4 text-sm text-red-700">
            {error}
          </div>
        )}

        <div className="mb-5 flex items-center justify-between">
          <p className="font-mono text-xs uppercase tracking-wider text-muted">
            {videos.length} video records
          </p>
          <button
            onClick={loadVideos}
            className="flex items-center gap-2 text-sm text-olive-dark hover:underline"
          >
            <RefreshCw size={15} />
            Refresh
          </button>
        </div>

        {loading ? (
          <p className="py-16 text-center text-muted">
            Loading video library...
          </p>
        ) : videos.length === 0 ? (
          <div className="rounded-xl border border-dashed border-sand bg-paper py-20 text-center">
            <VideoIcon size={35} className="mx-auto mb-4 text-muted" />
            <h2 className="text-lg font-medium text-ink">
              No videos uploaded yet
            </h2>
            <p className="mt-2 text-sm text-muted">
              Upload an MP4 video to begin an investigation.
            </p>
          </div>
        ) : (
          <div className="grid gap-5 md:grid-cols-2 xl:grid-cols-3">
            {videos.map((video) => (
              <div
                key={video.id}
                className="rounded-xl border border-sand bg-paper p-5"
              >
                <div className="mb-5 flex items-start justify-between gap-3">
                  <div className="flex h-11 w-11 items-center justify-center rounded-lg bg-olive/10 text-olive-dark">
                    <VideoIcon size={21} />
                  </div>
                  <span
                    className={`rounded-full px-3 py-1 font-mono text-[10px] uppercase tracking-wider ${statusStyle(video.processing_status)}`}
                  >
                    {video.processing_status}
                  </span>
                </div>

                <h2 className="truncate font-semibold text-ink">
                  {video.filename}
                </h2>

                <div className="mt-3 flex items-center gap-4 text-xs text-muted">
                  <span className="flex items-center gap-1">
                    <Clock size={13} />
                    {video.duration_seconds.toFixed(1)} sec
                  </span>
                  <span>
                    {new Date(video.created_at).toLocaleDateString()}
                  </span>
                </div>

                <p className="mt-4 line-clamp-3 min-h-[60px] text-sm leading-relaxed text-muted">
                  {video.video_summary || "Analysis is being processed."}
                </p>

                <button
                  disabled={video.processing_status !== "completed"}
                  onClick={() => navigate(`/videos/${video.id}`)}
                  className="mt-5 w-full rounded-lg border border-olive/30 py-2.5 text-sm font-medium text-olive-dark transition hover:bg-olive hover:text-white disabled:cursor-not-allowed disabled:opacity-40 disabled:hover:bg-transparent disabled:hover:text-olive-dark"
                >
                  {video.processing_status === "completed"
                    ? "Open Investigation"
                    : video.processing_status === "failed"
                      ? "Processing Failed"
                      : "Processing Video..."}
                </button>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}

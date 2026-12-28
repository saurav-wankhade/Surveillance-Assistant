
import { useEffect, useMemo, useState } from "react";
import { Activity, Clock, Filter, Radar, Search } from "lucide-react";
import { apiRequest } from "../services/api";
import type { Event, Observation } from "../types";

const VIDEO_ID = "e466449a-67ce-4553-9bbb-456a2c8cc9c0";

const concernStyles: Record<string, string> = {
  none: "border-[#A9B59B] bg-[#E8EDDF] text-[#46533D]",
  low: "border-[#D9B18D] bg-[#F5E9DC] text-[#A45F32]",
  moderate: "border-[#C8AD69] bg-[#F3EBD5] text-[#8C7136]",
  high: "border-[#C98E83] bg-[#F5E3DF] text-[#963F32]",
};

function formatTime(seconds: number) {
  const minutes = Math.floor(seconds / 60);
  const remaining = Math.floor(seconds % 60);
  return `${String(minutes).padStart(2, "0")}:${String(remaining).padStart(2, "0")}`;
}

export default function Events() {
  const [events, setEvents] = useState<Event[]>([]);
  const [observations, setObservations] = useState<Observation[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [search, setSearch] = useState("");
  const [sceneFilter, setSceneFilter] = useState("all");
  const [concernFilter, setConcernFilter] = useState("all");
  const [categoryFilter, setCategoryFilter] = useState("all");

  useEffect(() => {
    async function loadData() {
      try {
        const [eventData, observationData] = await Promise.all([
          apiRequest<Event[]>(`/videos/${VIDEO_ID}/events`),
          apiRequest<Observation[]>(`/videos/${VIDEO_ID}/observations`),
        ]);

        setEvents(eventData);
        setObservations(observationData);
      } catch {
        setError("Unable to load event intelligence. Check that the API is running.");
      } finally {
        setLoading(false);
      }
    }

    loadData();
  }, []);

  const categories = useMemo(
    () => [...new Set(events.map((event) => event.category))],
    [events],
  );

  const filteredEvents = useMemo(() => {
    return events.filter((event) => {
      const matchesSearch =
        event.description.toLowerCase().includes(search.toLowerCase()) ||
        event.entities.some((entity) =>
          entity.toLowerCase().includes(search.toLowerCase()),
        );

      const matchesScene =
        sceneFilter === "all" || event.scene_number.toString() === sceneFilter;

      const matchesConcern =
        concernFilter === "all" || event.concern_level === concernFilter;

      const matchesCategory =
        categoryFilter === "all" || event.category === categoryFilter;

      return matchesSearch && matchesScene && matchesConcern && matchesCategory;
    });
  }, [events, search, sceneFilter, concernFilter, categoryFilter]);

  const filteredObservations = useMemo(() => {
    return observations.filter((observation) => {
      const matchesSearch =
        observation.description.toLowerCase().includes(search.toLowerCase()) ||
        observation.entities.some((entity) =>
          entity.toLowerCase().includes(search.toLowerCase()),
        );

      const matchesScene =
        sceneFilter === "all" ||
        observation.scene_number.toString() === sceneFilter;

      return matchesSearch && matchesScene;
    });
  }, [observations, search, sceneFilter]);

  if (loading) {
    return <div className="p-8 text-sm text-muted">Loading event intelligence...</div>;
  }

  if (error) {
    return <div className="p-8 text-sm text-red-700">{error}</div>;
  }

  return (
    <div className="min-h-screen p-8">
      {/* Header */}
      <div className="mb-8">
        <p className="mb-2 font-mono text-[10px] tracking-[0.2em] text-olive">
          AEROSCOPE / EVENT INTELLIGENCE
        </p>
        <div className="flex flex-wrap items-end justify-between gap-4">
          <div>
            <h1 className="text-3xl font-semibold tracking-tight">
              Events & Observations
            </h1>
            <p className="mt-2 text-sm text-muted">
              Review detected activity and timestamped visual evidence.
            </p>
          </div>
          <div className="flex items-center gap-2 border border-[#D8D0B9] bg-paper px-4 py-2">
            <Activity size={15} className="text-olive" />
            <span className="font-mono text-[10px]">
              {events.length} EVENTS / {observations.length} OBSERVATIONS
            </span>
          </div>
        </div>
      </div>

      {/* Search and filters */}
      <section className="mb-6 border border-[#D8D0B9] bg-paper p-4">
        <div className="mb-4 flex items-center gap-2 font-mono text-[10px] tracking-wider text-muted">
          <Filter size={13} />
          SEARCH & FILTER RECORDS
        </div>

        <div className="grid grid-cols-1 gap-3 md:grid-cols-2 xl:grid-cols-4">
          <div className="relative">
            <Search
              size={15}
              className="absolute left-3 top-1/2 -translate-y-1/2 text-muted"
            />
            <input
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Search activity or entity..."
              className="w-full border border-[#D8D0B9] bg-[#FAF8F1] py-2.5 pl-9 pr-3 text-sm outline-none focus:border-olive"
            />
          </div>

          <select
            value={sceneFilter}
            onChange={(e) => setSceneFilter(e.target.value)}
            className="border border-[#D8D0B9] bg-[#FAF8F1] px-3 py-2.5 text-sm outline-none focus:border-olive"
          >
            <option value="all">All scenes</option>
            {[1, 2, 3, 4, 5].map((scene) => (
              <option key={scene} value={scene}>
                Scene {scene}
              </option>
            ))}
          </select>

          <select
            value={concernFilter}
            onChange={(e) => setConcernFilter(e.target.value)}
            className="border border-[#D8D0B9] bg-[#FAF8F1] px-3 py-2.5 text-sm outline-none focus:border-olive"
          >
            <option value="all">All concern levels</option>
            <option value="none">None</option>
            <option value="low">Low</option>
            <option value="moderate">Moderate</option>
            <option value="high">High</option>
          </select>

          <select
            value={categoryFilter}
            onChange={(e) => setCategoryFilter(e.target.value)}
            className="border border-[#D8D0B9] bg-[#FAF8F1] px-3 py-2.5 text-sm outline-none focus:border-olive"
          >
            <option value="all">All categories</option>
            {categories.map((category) => (
              <option key={category} value={category}>
                {category}
              </option>
            ))}
          </select>
        </div>
      </section>

      {/* Event timeline */}
      <section className="mb-8">
        <div className="mb-4 flex items-center justify-between">
          <div>
            <p className="font-mono text-[10px] tracking-wider text-muted">
              DETECTED ACTIVITY
            </p>
            <h2 className="mt-1 text-xl font-semibold">Event Timeline</h2>
          </div>
          <span className="font-mono text-xs text-muted">
            {filteredEvents.length} RESULTS
          </span>
        </div>

        {filteredEvents.length === 0 ? (
          <div className="border border-[#D8D0B9] bg-paper p-8 text-center text-sm text-muted">
            No events match your filters.
          </div>
        ) : (
          <div className="space-y-3">
            {filteredEvents.map((event) => (
              <article
                key={event.id}
                className="border border-[#D8D0B9] bg-paper p-5"
              >
                <div className="flex flex-wrap items-start justify-between gap-3">
                  <div className="flex items-center gap-3">
                    <div className="flex h-10 w-10 items-center justify-center border border-[#D8D0B9] bg-cream">
                      <Radar size={18} className="text-olive" />
                    </div>
                    <div>
                      <h3 className="font-semibold capitalize">
                        {event.category}
                      </h3>
                      <p className="mt-1 font-mono text-[10px] text-muted">
                        SCENE {String(event.scene_number).padStart(2, "0")}
                      </p>
                    </div>
                  </div>

                  <span
                    className={`border px-3 py-1 font-mono text-[10px] uppercase ${
                      concernStyles[event.concern_level] ?? concernStyles.none
                    }`}
                  >
                    {event.concern_level} concern
                  </span>
                </div>

                <p className="my-4 text-sm leading-6 text-[#625F52]">
                  {event.description}
                </p>

                <div className="flex flex-wrap items-center justify-between gap-3 border-t border-[#E5DFCE] pt-3">
                  <div className="flex flex-wrap gap-2">
                    {event.entities.map((entity) => (
                      <span
                        key={entity}
                        className="border border-[#D8D0B9] bg-cream px-2 py-1 font-mono text-[10px] text-[#625F52]"
                      >
                        {entity}
                      </span>
                    ))}
                  </div>

                  <div className="flex items-center gap-2 font-mono text-xs text-muted">
                    <Clock size={13} />
                    {formatTime(event.start_seconds)} – {formatTime(event.end_seconds)}
                  </div>
                </div>
              </article>
            ))}
          </div>
        )}
      </section>

      {/* Observation records */}
      <section>
        <div className="mb-4">
          <p className="font-mono text-[10px] tracking-wider text-muted">
            RAW EVIDENCE RECORDS
          </p>
          <h2 className="mt-1 text-xl font-semibold">Observation Log</h2>
        </div>

        <div className="overflow-x-auto border border-[#D8D0B9] bg-paper">
          <table className="w-full min-w-[750px] text-left">
            <thead className="border-b border-[#D8D0B9] bg-[#EDE8D9]">
              <tr className="font-mono text-[10px] tracking-wider text-muted">
                <th className="px-4 py-3">TIMESTAMP</th>
                <th className="px-4 py-3">SCENE</th>
                <th className="px-4 py-3">OBSERVATION</th>
                <th className="px-4 py-3">ENTITIES</th>
                <th className="px-4 py-3">EVIDENCE</th>
              </tr>
            </thead>

            <tbody className="divide-y divide-[#E5DFCE]">
              {filteredObservations.map((observation) => (
                <tr key={observation.id} className="hover:bg-cream/60">
                  <td className="whitespace-nowrap px-4 py-4 font-mono text-xs">
                    {observation.timestamp}
                  </td>
                  <td className="px-4 py-4 font-mono text-xs">
                    {String(observation.scene_number).padStart(2, "0")}
                  </td>
                  <td className="max-w-md px-4 py-4 text-sm leading-5 text-[#625F52]">
                    {observation.description}
                  </td>
                  <td className="px-4 py-4">
                    <div className="flex flex-wrap gap-1">
                      {observation.entities.map((entity) => (
                        <span
                          key={entity}
                          className="bg-cream px-2 py-1 font-mono text-[9px]"
                        >
                          {entity}
                        </span>
                      ))}
                    </div>
                  </td>
                  <td className="whitespace-nowrap px-4 py-4 font-mono text-[9px] uppercase text-olive-dark">
                    {observation.evidence_type === "direct_observation"
                      ? "Direct"
                      : "Inference"}
                  </td>
                </tr>
              ))}

              {filteredObservations.length === 0 && (
                <tr>
                  <td colSpan={5} className="px-4 py-8 text-center text-sm text-muted">
                    No observations match your filters.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
        <p className="mt-3 text-right font-mono text-[10px] text-muted">
          DISPLAYING {filteredObservations.length} OF {observations.length} RECORDS
        </p>
      </section>
    </div>
  );
}

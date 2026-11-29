import { useEffect, useMemo, useState } from "react";
import { api, type TraceEvent } from "../lib/api";
import { useHospitalSocket } from "../lib/ws";
import { Badge, Connection, timeOf } from "./staff/ui";

const AGENT_TONE: Record<string, string> = {
  intake: "border-sky-500",
  redflag: "border-red-500",
  redflags: "border-red-500",
  triage: "border-violet-500",
  followup: "border-amber-500",
  summary: "border-emerald-500",
  interpreter: "border-cyan-500",
  teachback: "border-pink-500",
  civic: "border-orange-500",
  orchestrator: "border-slate-500",
};

interface TracePanelProps {
  /** Only this session's events; all sessions when omitted. */
  sessionId?: string | null;
  maxHeight?: string;
}

/** Agent trace timeline: /api/trace plus live `trace` websocket events. */
export default function TracePanel({ sessionId, maxHeight = "32rem" }: TracePanelProps) {
  const [events, setEvents] = useState<TraceEvent[]>([]);
  const [agent, setAgent] = useState("all");
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const ctl = new AbortController();
    api.getTrace(sessionId, ctl.signal).then(
      (t) => {
        setEvents(t);
        setError(null);
      },
      (e: unknown) => {
        if (!ctl.signal.aborted) setError(e instanceof Error ? e.message : "Cannot load trace");
      },
    );
    return () => ctl.abort();
  }, [sessionId]);

  const { connected } = useHospitalSocket((ev) => {
    if (ev.type !== "trace") return;
    if (sessionId && ev.data.session_id !== sessionId) return;
    setEvents((prev) => [...prev, ev.data].slice(-500));
  });

  const agents = useMemo(() => ["all", ...Array.from(new Set(events.map((e) => e.agent)))], [events]);
  const shown = (agent === "all" ? events : events.filter((e) => e.agent === agent)).slice().reverse();
  const llm = events.filter((e) => e.decided_by.includes("llm")).length;

  return (
    <div>
      <div className="mb-3 flex flex-wrap items-center gap-2 text-sm">
        <Connection connected={connected} />
        <span className="text-muted">
          {events.length} steps · {llm} with LLM · {events.length - llm} rules-only
        </span>
        <div className="ml-auto flex flex-wrap gap-1">
          {agents.map((a) => (
            <button
              key={a}
              type="button"
              onClick={() => setAgent(a)}
              className={`rounded-full px-2.5 py-0.5 text-xs font-semibold ${
                agent === a ? "bg-brand-600 text-white" : "bg-slate-100 text-slate-700 hover:bg-slate-200"
              }`}
            >
              {a}
            </button>
          ))}
        </div>
      </div>
      {error && <p className="mb-2 text-sm text-danger-700">{error}</p>}
      {shown.length === 0 && !error && <p className="text-sm text-muted">No agent steps yet. Start a kiosk visit to see them here.</p>}
      <ol className="space-y-2 overflow-y-auto pr-1" style={{ maxHeight }}>
        {shown.map((e, i) => (
          <li
            key={`${e.ts}-${i}`}
            className={`rounded-lg border border-slate-200 border-l-4 bg-white px-3 py-2 text-sm ${AGENT_TONE[e.agent] ?? "border-slate-400"}`}
          >
            <div className="flex flex-wrap items-center gap-x-2 gap-y-1">
              <span className="font-mono text-xs text-muted">{timeOf(e.ts)}</span>
              <strong>{e.agent}</strong>
              <span className="text-muted">›</span>
              <span>{e.action}</span>
              <span className="ml-auto flex items-center gap-1.5">
                <Badge tone={e.decided_by.includes("llm") ? "violet" : "green"}>{e.decided_by}</Badge>
                <Badge>{e.provider}</Badge>
                <span className="font-mono text-xs text-muted">{Math.round(e.latency_ms)} ms</span>
              </span>
            </div>
            <p className="mt-1 text-slate-600">
              <span className="text-muted">in:</span> {e.input_summary} <span className="text-muted">→ out:</span>{" "}
              <span className="font-medium text-ink">{e.output_summary}</span>
            </p>
          </li>
        ))}
      </ol>
    </div>
  );
}

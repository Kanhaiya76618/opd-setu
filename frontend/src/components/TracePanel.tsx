import { Fragment, useCallback, useEffect, useMemo, useState } from "react";
import { api, type TraceEvent } from "../lib/api";
import { useHospitalSocket } from "../lib/ws";
import { ArrowRightIcon, ClockIcon, RulesIcon, ShieldIcon, SparkIcon } from "./staff/icons";
import { Badge, Connection, EmptyState, ErrorState, SkeletonRows, timeOf } from "./staff/ui";

/** Orchestration order shown in the pipeline strip (docs/ARCHITECTURE.md section 3). */
const PIPELINE: { key: string; label: string; role: string }[] = [
  { key: "intake", label: "Intake", role: "extract" },
  { key: "redflag", label: "RedFlag gate", role: "rules only" },
  { key: "followup", label: "FollowUp", role: "plan" },
  { key: "triage", label: "Triage", role: "route" },
  { key: "summary", label: "Summary", role: "write" },
  { key: "teachback", label: "TeachBack", role: "check" },
  { key: "civic", label: "Civic", role: "schemes" },
];
const EXTRA_LANES: Record<string, string> = {
  interpreter: "Interpreter",
  queuedesk: "Queue desk",
  speechservice: "Speech",
  orchestrator: "Orchestrator",
};

/** "RedFlagGate" -> "redflag", "FollowUpPlanner" -> "followup", "TriageAgent" -> "triage". */
export function laneKey(agent: string): string {
  const k = agent.toLowerCase().replace(/[^a-z]/g, "");
  return k.replace(/(agent|gate|planner|service)$/, "") || k;
}
const laneLabel = (key: string, raw: string) =>
  PIPELINE.find((p) => p.key === key)?.label ?? EXTRA_LANES[laneKey(raw)] ?? EXTRA_LANES[key] ?? raw;

const LANE_CAP = 12;
const isLlm = (e: TraceEvent) => e.decided_by.includes("llm");
const ms = (e: TraceEvent) => Math.round(e.latency_ms);

function kindOf(events: TraceEvent[]): "idle" | "rules" | "llm" | "mixed" {
  if (events.length === 0) return "idle";
  const llm = events.filter(isLlm).length;
  return llm === 0 ? "rules" : llm === events.length ? "llm" : "mixed";
}
const KIND_CLS = {
  idle: "border-slate-200 bg-slate-50 text-slate-400",
  rules: "border-emerald-300 bg-emerald-50 text-emerald-900",
  llm: "border-violet-300 bg-violet-50 text-violet-900",
  mixed: "border-violet-300 bg-gradient-to-br from-emerald-50 to-violet-50 text-slate-900",
} as const;
const CHIP_CLS = {
  rules: "border-emerald-300 bg-emerald-50 text-emerald-900",
  llm: "border-violet-300 bg-violet-50 text-violet-900",
} as const;

interface TracePanelProps {
  /** Only this session's events; all sessions when omitted. */
  sessionId?: string | null;
  maxHeight?: string;
}

/** Agent trace: pipeline strip + swimlanes (rules vs LLM, latency) + full step log. */
export default function TracePanel({ sessionId, maxHeight = "32rem" }: TracePanelProps) {
  const [events, setEvents] = useState<TraceEvent[] | null>(null);
  const [lane, setLane] = useState("all");
  const [error, setError] = useState<string | null>(null);
  const [tick, setTick] = useState(0);

  const retry = useCallback(() => {
    setError(null);
    setEvents(null);
    setTick((n) => n + 1);
  }, []);

  useEffect(() => {
    const ctl = new AbortController();
    api.getTrace(sessionId, ctl.signal).then(
      (t) => {
        setEvents(t);
        setError(null);
      },
      (e: unknown) => {
        if (!ctl.signal.aborted) {
          setError(e instanceof Error ? e.message : "Cannot load trace");
          setEvents((p) => p ?? []);
        }
      },
    );
    return () => ctl.abort();
  }, [sessionId, tick]);

  const { connected } = useHospitalSocket((ev) => {
    if (ev.type !== "trace") return;
    if (sessionId && ev.data.session_id !== sessionId) return;
    setEvents((prev) => [...(prev ?? []), ev.data].slice(-500));
  });

  const list = events ?? [];
  const lanes = useMemo(() => {
    const byKey = new Map<string, { key: string; raw: string; events: TraceEvent[] }>();
    for (const e of list) {
      const key = laneKey(e.agent);
      const l = byKey.get(key) ?? { key, raw: e.agent, events: [] };
      l.events.push(e);
      byKey.set(key, l);
    }
    const ordered: { key: string; raw: string; events: TraceEvent[] }[] = [];
    for (const p of PIPELINE) ordered.push(byKey.get(p.key) ?? { key: p.key, raw: p.label, events: [] });
    for (const [k, v] of byKey) if (!PIPELINE.some((p) => p.key === k)) ordered.push(v);
    return ordered;
  }, [list]);

  const llm = list.filter(isLlm).length;
  const total = list.reduce((a, e) => a + e.latency_ms, 0);
  const shownLanes = lane === "all" ? lanes.filter((l) => l.events.length > 0) : lanes.filter((l) => l.key === lane);
  const log = (lane === "all" ? list : list.filter((e) => laneKey(e.agent) === lane)).slice().reverse();

  if (events === null) return <SkeletonRows rows={4} />;

  return (
    <div className="space-y-3">
      <div className="flex flex-wrap items-center gap-x-4 gap-y-1 text-xs">
        <Connection connected={connected} />
        <span className="text-muted tnum">
          {list.length} steps · <b className="text-rules">{list.length - llm} rules</b> · <b className="text-llm">{llm} LLM</b> ·{" "}
          {Math.round(total)} ms total
        </span>
        <span className="ml-auto flex items-center gap-3 text-muted">
          <span className="flex items-center gap-1"><span className="size-2.5 rounded-sm bg-emerald-500" /> rules</span>
          <span className="flex items-center gap-1"><span className="size-2.5 rounded-sm bg-violet-500" /> LLM</span>
        </span>
      </div>
      {error && <ErrorState message={error} onRetry={retry} />}

      {/* Orchestration pipeline: Intake -> RedFlag gate -> FollowUp -> Triage -> Summary -> TeachBack -> Civic */}
      <ol aria-label="Orchestration pipeline" className="flex flex-wrap items-stretch gap-y-2">
        {PIPELINE.map((p, i) => {
          const ev = lanes.find((l) => l.key === p.key)?.events ?? [];
          const kind = kindOf(ev);
          const avg = ev.length ? Math.round(ev.reduce((a, e) => a + e.latency_ms, 0) / ev.length) : null;
          const on = lane === p.key;
          return (
            <Fragment key={p.key}>
              <li>
                <button
                  type="button"
                  aria-pressed={on}
                  onClick={() => setLane(on ? "all" : p.key)}
                  className={`flex h-full min-w-[6.4rem] flex-col rounded-lg border px-2.5 py-1.5 text-left transition ${KIND_CLS[kind]} ${on ? "ring-2 ring-brand-600" : "hover:brightness-95"}`}
                >
                  <span className="flex items-center gap-1 text-xs font-bold">
                    {p.key === "redflag" ? <ShieldIcon className="size-3.5" /> : kind === "llm" || kind === "mixed" ? <SparkIcon className="size-3.5" /> : <RulesIcon className="size-3.5" />}
                    {p.label}
                  </span>
                  <span className="text-[0.7rem] opacity-80">{p.role}</span>
                  <span className="mt-0.5 font-mono text-[0.7rem] tnum">
                    {ev.length ? `${ev.length}× · ${avg} ms` : "no steps"}
                  </span>
                </button>
              </li>
              {i < PIPELINE.length - 1 && (
                <li aria-hidden="true" className="flex items-center px-0.5 text-slate-300">
                  <ArrowRightIcon className="size-4" />
                </li>
              )}
            </Fragment>
          );
        })}
      </ol>

      {list.length === 0 ? (
        <EmptyState icon={<RulesIcon />} title="No agent steps yet" hint="Run a kiosk visit (try Paati’s visit) and every agent decision appears here live." />
      ) : (
        <>
          <div className="space-y-1.5 rounded-lg border border-slate-200 bg-slate-50/60 p-2" role="list" aria-label="Agent swimlanes">
            {shownLanes.map((l) => (
              <div key={l.key} role="listitem" className="flex items-start gap-2">
                <span className="w-28 shrink-0 pt-1 text-xs font-bold text-slate-700">{laneLabel(l.key, l.raw)}</span>
                <div className="flex min-w-0 flex-1 flex-wrap gap-1">
                  {l.events.length > LANE_CAP && (
                    <span className="px-1 py-0.5 text-[0.7rem] text-muted tnum">+{l.events.length - LANE_CAP} earlier</span>
                  )}
                  {l.events.slice(-LANE_CAP).map((e, i) => (
                    <span
                      key={`${e.ts}-${i}`}
                      title={`${e.action}: ${e.output_summary}`}
                      className={`inline-flex max-w-full items-center gap-1 rounded-md border px-1.5 py-0.5 text-[0.7rem] ${/fail|error/.test(e.action) ? "border-red-300 bg-red-50 text-red-900" : CHIP_CLS[isLlm(e) ? "llm" : "rules"]}`}
                    >
                      <span className="truncate font-semibold">{e.action}</span>
                      <span className="inline-flex items-center gap-0.5 font-mono opacity-80 tnum"><ClockIcon className="size-3" />{ms(e)}</span>
                    </span>
                  ))}
                </div>
              </div>
            ))}
          </div>

          <details open className="group">
            <summary className="cursor-pointer text-xs font-bold text-muted">Step log ({log.length})</summary>
            <ol className="mt-2 space-y-1.5 overflow-y-auto pr-1" style={{ maxHeight }}>
              {log.map((e, i) => (
                <li
                  key={`${e.ts}-${i}`}
                  className={`rounded-lg border border-slate-200 border-l-4 bg-white px-3 py-1.5 text-sm ${isLlm(e) ? "border-l-violet-500" : "border-l-emerald-500"}`}
                >
                  <div className="flex flex-wrap items-center gap-x-2 gap-y-1">
                    <span className="font-mono text-xs text-muted tnum">{timeOf(e.ts)}</span>
                    <strong>{laneLabel(laneKey(e.agent), e.agent)}</strong>
                    <span className="text-muted">›</span>
                    <span>{e.action}</span>
                    <span className="ml-auto flex items-center gap-1.5">
                      <Badge tone={isLlm(e) ? "violet" : "green"}>{e.decided_by}</Badge>
                      <Badge>{e.provider}</Badge>
                      <span className="font-mono text-xs text-muted tnum">{ms(e)} ms</span>
                    </span>
                  </div>
                  <p className="mt-0.5 text-xs text-slate-600">
                    <span className="text-muted">in:</span> {e.input_summary} <span className="text-muted">→ out:</span>{" "}
                    <span className="font-medium text-ink">{e.output_summary}</span>
                  </p>
                </li>
              ))}
            </ol>
          </details>
        </>
      )}
    </div>
  );
}

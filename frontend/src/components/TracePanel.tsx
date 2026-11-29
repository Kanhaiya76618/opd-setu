import { Fragment, useCallback, useEffect, useMemo, useRef, useState } from "react";
import { AnimatePresence, motion, useReducedMotion } from "motion/react";
import { api, type TraceEvent } from "../lib/api";
import { useHospitalSocket } from "../lib/ws";
import { ArrowRightIcon, ClockIcon, RulesIcon, ShieldIcon, SparkIcon } from "./staff/icons";
import { SPRING } from "./staff/motion";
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
/** A trace event with a stable id so list keys survive slicing and re-ordering. */
type Ev = TraceEvent & { _id: number };
type Lane = { key: string; raw: string; events: Ev[] };
interface Flow { id: number; from: string; to: string; label: string; llm: boolean }
const GLOW = { rules: "rgba(4,120,87,0.55)", llm: "rgba(109,40,217,0.55)" } as const;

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
  const [events, setEvents] = useState<Ev[] | null>(null);
  const reduce = useReducedMotion();
  const seq = useRef(0);
  const withId = useCallback((e: TraceEvent): Ev => ({ ...e, _id: ++seq.current }), []);
  const [active, setActive] = useState<{ key: string; n: number } | null>(null);
  const [flows, setFlows] = useState<Flow[]>([]);
  const [now, setNow] = useState<Ev | null>(null);
  const lastLane = useRef<string | null>(null);
  const pipeRef = useRef<HTMLOListElement>(null);
  const nodeRefs = useRef(new Map<string, HTMLButtonElement>());
  const replayed = useRef(false);
  const timers = useRef<number[]>([]);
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
        setEvents(t.map(withId));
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
  }, [sessionId, tick, withId]);

  useEffect(() => () => timers.current.forEach((t) => window.clearTimeout(t)), []);

  /** Light up one pipeline node and send a chip flowing from the previous node to it. */
  const orchestrate = useCallback(
    (e: Ev, from: string | null) => {
      const key = laneKey(e.agent);
      setNow(e);
      if (!PIPELINE.some((p) => p.key === key)) return;
      setActive({ key, n: e._id });
      timers.current.push(window.setTimeout(() => setActive((a) => (a && a.n === e._id ? null : a)), 1300));
      if (!reduce && from && from !== key && PIPELINE.some((p) => p.key === from)) {
        const f: Flow = { id: e._id, from, to: key, label: e.action, llm: isLlm(e) };
        setFlows((p) => [...p.slice(-4), f]);
      }
    },
    [reduce],
  );

  const { connected } = useHospitalSocket((ev) => {
    if (ev.type !== "trace") return;
    if (sessionId && ev.data.session_id !== sessionId) return;
    const e = withId(ev.data);
    replayed.current = true;
    setEvents((prev) => [...(prev ?? []), e].slice(-500));
    orchestrate(e, lastLane.current);
    lastLane.current = laneKey(e.agent);
  });

  // On first load, replay the latest run through the pipeline so the orchestration is visible.
  useEffect(() => {
    if (!events || events.length === 0 || replayed.current || reduce) return;
    replayed.current = true;
    const last = new Map<string, Ev>();
    for (const e of events) last.set(laneKey(e.agent), e);
    const seqEvents = PIPELINE.map((p) => last.get(p.key)).filter((e): e is Ev => !!e);
    let prev: string | null = null;
    seqEvents.forEach((e, i) => {
      const from = prev;
      timers.current.push(window.setTimeout(() => orchestrate(e, from), 500 + i * 650));
      prev = laneKey(e.agent);
    });
    lastLane.current = events.length ? laneKey(events[events.length - 1]!.agent) : null;
  }, [events, reduce, orchestrate]);

  const centerOf = (key: string) => {
    const el = nodeRefs.current.get(key);
    return el ? { x: el.offsetLeft + el.offsetWidth / 2, y: el.offsetTop + el.offsetHeight / 2 } : null;
  };

  const list = events ?? [];
  const lanes = useMemo(() => {
    const byKey = new Map<string, Lane>();
    for (const e of list) {
      const key = laneKey(e.agent);
      const l = byKey.get(key) ?? { key, raw: e.agent, events: [] };
      l.events.push(e);
      byKey.set(key, l);
    }
    const ordered: Lane[] = [];
    for (const p of PIPELINE) ordered.push(byKey.get(p.key) ?? { key: p.key, raw: p.label, events: [] });
    for (const [k, v] of byKey) if (!PIPELINE.some((p) => p.key === k)) ordered.push(v);
    return ordered;
  }, [list]);

  const reached = PIPELINE.reduce((m, p, i) => (lanes.find((l) => l.key === p.key)?.events.length ? i + 1 : m), 0);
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
      <div className="rounded-xl border border-slate-200 bg-gradient-to-b from-slate-50 to-white p-3">
        <div className="mb-2 flex items-center gap-3">
          <div className="h-1.5 flex-1 overflow-hidden rounded-full bg-slate-200" aria-hidden="true">
            <motion.div
              className="h-full origin-left rounded-full bg-gradient-to-r from-emerald-600 to-violet-600"
              animate={{ scaleX: reached / PIPELINE.length }}
              transition={{ duration: 0.6, ease: [0.22, 1, 0.36, 1] }}
            />
          </div>
          <span className="text-xs font-semibold text-muted tnum">{reached}/{PIPELINE.length} stages reached</span>
        </div>
        <ol aria-label="Orchestration pipeline" ref={pipeRef} className="relative flex flex-wrap items-stretch gap-y-2">
          {PIPELINE.map((p, i) => {
            const ev = lanes.find((l) => l.key === p.key)?.events ?? [];
            const kind = kindOf(ev);
            const avg = ev.length ? Math.round(ev.reduce((a, e) => a + e.latency_ms, 0) / ev.length) : null;
            const on = lane === p.key;
            const lit = active?.key === p.key;
            const glow = kind === "llm" || kind === "mixed" ? GLOW.llm : GLOW.rules;
            const nextHas = (lanes.find((l) => l.key === PIPELINE[i + 1]?.key)?.events.length ?? 0) > 0;
            return (
              <Fragment key={p.key}>
                <li>
                  <motion.button
                    ref={(el) => {
                      if (el) nodeRefs.current.set(p.key, el);
                    }}
                    type="button"
                    aria-pressed={on}
                    onClick={() => setLane(on ? "all" : p.key)}
                    animate={lit ? { scale: [1, 1.08, 1.03], boxShadow: [`0 0 0 0 ${glow}`, `0 0 0 10px rgba(0,0,0,0)`, `0 0 14px 2px ${glow}`] } : { scale: 1, boxShadow: "0 0 0 0 rgba(0,0,0,0)" }}
                    transition={{ duration: 0.6 }}
                    whileTap={{ scale: 0.96 }}
                    className={`relative flex h-full min-w-[6.4rem] flex-col rounded-lg border px-2.5 py-1.5 text-left transition-colors duration-500 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-brand-600 ${KIND_CLS[kind]} ${on ? "ring-2 ring-brand-600" : "hover:brightness-95"}`}
                  >
                    <span className="flex items-center gap-1 text-xs font-bold">
                      {p.key === "redflag" ? <ShieldIcon className="size-3.5" /> : kind === "llm" || kind === "mixed" ? <SparkIcon className="size-3.5" /> : <RulesIcon className="size-3.5" />}
                      {p.label}
                      {lit && (
                        <motion.span
                          aria-hidden="true"
                          className={`ml-auto size-2 rounded-full ${kind === "llm" ? "bg-violet-600" : "bg-emerald-600"}`}
                          animate={{ opacity: [1, 0.2, 1] }}
                          transition={{ duration: 0.5, repeat: 2 }}
                        />
                      )}
                    </span>
                    <span className="text-[0.7rem] opacity-80">{p.role}</span>
                    <span className="mt-0.5 font-mono text-[0.7rem] tnum">
                      {ev.length ? `${ev.length}× · ${avg} ms` : "no steps"}
                    </span>
                  </motion.button>
                </li>
                {i < PIPELINE.length - 1 && (
                  <li aria-hidden="true" className={`flex items-center px-0.5 transition-colors duration-500 ${ev.length && nextHas ? "text-emerald-600" : "text-slate-400"}`}>
                    <ArrowRightIcon className="size-4" />
                  </li>
                )}
              </Fragment>
            );
          })}
          <AnimatePresence>
            {flows.map((f) => {
              const a = centerOf(f.from);
              const b = centerOf(f.to);
              if (!a || !b) return null;
              return (
                <span key={f.id} aria-hidden="true" className="pointer-events-none absolute z-10 size-0" style={{ left: a.x, top: a.y }}>
                  <motion.span
                    initial={{ x: 0, y: 0, opacity: 0, scale: 0.6 }}
                    animate={{ x: b.x - a.x, y: b.y - a.y, opacity: [0, 1, 1, 0], scale: [0.6, 1, 1, 0.85] }}
                    transition={{ duration: 0.95, ease: "easeInOut", times: [0, 0.15, 0.82, 1] }}
                    onAnimationComplete={() => setFlows((p) => p.filter((x) => x.id !== f.id))}
                    className={`absolute -translate-x-1/2 -translate-y-1/2 whitespace-nowrap rounded-full px-2 py-0.5 text-[0.7rem] font-bold text-white shadow-md ${f.llm ? "bg-violet-700" : "bg-emerald-700"}`}
                  >
                    {f.label}
                  </motion.span>
                </span>
              );
            })}
          </AnimatePresence>
        </ol>
        <div role="status" className="mt-2 flex min-h-6 items-center gap-2 text-xs text-muted">
          <span className="font-semibold uppercase tracking-wide">Latest</span>
          <AnimatePresence mode="wait" initial={false}>
            {now ? (
              <motion.span
                key={now._id}
                initial={{ opacity: 0, y: 6 }}
                animate={{ opacity: 1, y: 0 }}
                exit={{ opacity: 0, y: -6, transition: { duration: 0.1 } }}
                transition={{ duration: 0.2 }}
                className="flex min-w-0 items-center gap-1.5 text-slate-800"
              >
                <strong>{laneLabel(laneKey(now.agent), now.agent)}</strong>
                <span className="text-muted">›</span>
                <span className="truncate">{now.action}</span>
                <Badge tone={isLlm(now) ? "violet" : "green"}>{isLlm(now) ? "LLM proposes" : "rules decide"}</Badge>
              </motion.span>
            ) : (
              <span key="idle" className="text-muted">Waiting for the next agent step…</span>
            )}
          </AnimatePresence>
        </div>
      </div>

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
                  <AnimatePresence initial={false}>
                  {l.events.slice(-LANE_CAP).map((e) => (
                    <motion.span
                      key={e._id}
                      initial={{ opacity: 0, scale: 0.5, y: -8 }}
                      animate={{ opacity: 1, scale: 1, y: 0 }}
                      transition={SPRING}
                      title={`${e.action}: ${e.output_summary}`}
                      className={`inline-flex max-w-full items-center gap-1 rounded-md border px-1.5 py-0.5 text-[0.7rem] ${/fail|error/.test(e.action) ? "border-red-300 bg-red-50 text-red-900" : CHIP_CLS[isLlm(e) ? "llm" : "rules"]}`}
                    >
                      <span className="truncate font-semibold">{e.action}</span>
                      <span className="inline-flex items-center gap-0.5 font-mono opacity-80 tnum"><ClockIcon className="size-3" />{ms(e)}</span>
                    </motion.span>
                  ))}
                  </AnimatePresence>
                </div>
              </div>
            ))}
          </div>

          <details open className="group">
            <summary className="cursor-pointer text-xs font-bold text-muted">Step log ({log.length})</summary>
            <ol className="mt-2 space-y-1.5 overflow-y-auto pr-1" style={{ maxHeight }}>
              <AnimatePresence initial={false}>
              {log.map((e) => (
                <motion.li
                  key={e._id}
                  initial={{ opacity: 0, x: -14, backgroundColor: "#fef3c7" }}
                  animate={{ opacity: 1, x: 0, backgroundColor: "#ffffff" }}
                  transition={{ duration: 0.4 }}
                  className={`rounded-lg border border-slate-200 border-l-4 px-3 py-1.5 text-sm ${isLlm(e) ? "border-l-violet-500" : "border-l-emerald-500"}`}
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
                </motion.li>
              ))}
              </AnimatePresence>
            </ol>
          </details>
        </>
      )}
    </div>
  );
}

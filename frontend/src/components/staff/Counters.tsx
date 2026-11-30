// Emergency counters: data hook, the desk panel (one tile per counter + waitlist) and shared
// pieces used by the focused /counter/:id screen.

import { useCallback, useEffect, useState } from "react";
import { AnimatePresence, motion } from "motion/react";
import { Link } from "react-router-dom";
import { api, ApiError, type CounterInfo, type CountersResponse, type Language } from "../../lib/api";
import { useHospitalSocket } from "../../lib/ws";
import { CheckIcon, ShieldIcon } from "./icons";
import { SPRING } from "./motion";
import { Badge, btnDanger, btnGhost, Card, EmptyState, ErrorState, timeOf } from "./ui";

export function detectLang(text: string): Language {
  if (/[஀-௿]/.test(text)) return "ta";
  if (/[ऀ-ॿ]/.test(text)) return "hi";
  return "en";
}

/** "12 min" / "1 h 05 min" since an ISO time. */
export function elapsed(iso?: string | null, now = Date.now()): string {
  if (!iso) return "-";
  const t = new Date(iso).getTime();
  if (Number.isNaN(t)) return "-";
  const m = Math.max(0, Math.floor((now - t) / 60000));
  if (m < 1) return "just now";
  return m < 60 ? `${m} min` : `${Math.floor(m / 60)} h ${String(m % 60).padStart(2, "0")} min`;
}

export function useNow(everyMs = 15000): number {
  const [now, setNow] = useState(() => Date.now());
  useEffect(() => {
    const t = window.setInterval(() => setNow(Date.now()), everyMs);
    return () => window.clearInterval(t);
  }, [everyMs]);
  return now;
}

/** All counters plus the waitlist: live via counter.updated, with a 5 s refetch as a safety net. */
export function useCounters(): { data: CountersResponse | null; error: string | null; reload: () => void; connected: boolean } {
  const [data, setData] = useState<CountersResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const reload = useCallback(() => {
    api.getCounters().then(
      (d) => {
        setData(d);
        setError(null);
      },
      (e: unknown) => setError(e instanceof Error ? e.message : "Cannot load the emergency counters"),
    );
  }, []);
  useEffect(() => {
    reload();
    const t = window.setInterval(() => {
      if (!document.hidden) reload();
    }, 5000);
    return () => window.clearInterval(t);
  }, [reload]);
  const { connected } = useHospitalSocket((ev) => {
    if (ev.type === "counter.updated" || ev.type === "redflag.alert") reload();
  });
  return { data, error, reload, connected };
}

/** "Done — free this counter" with an inline confirm step. */
export function ReleaseButton({ counter, onDone, big }: { counter: CounterInfo; onDone: () => void; big?: boolean }) {
  const [confirming, setConfirming] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const run = async () => {
    setBusy(true);
    setError(null);
    try {
      await api.releaseCounter(counter.id);
      setConfirming(false);
      onDone();
    } catch (e) {
      setError(e instanceof ApiError ? e.message : "Could not free the counter");
    } finally {
      setBusy(false);
    }
  };
  const size = big ? "min-h-20 px-8 text-2xl" : "";
  if (!confirming) {
    return (
      <button type="button" disabled={counter.status !== "busy"} onClick={() => setConfirming(true)} className={`${btnDanger} ${size}`}>
        <CheckIcon className={big ? "size-6" : "size-4"} /> Done — free this counter
      </button>
    );
  }
  return (
    <div role="alertdialog" aria-label={`Free counter ${counter.id}`} className="flex flex-wrap items-center gap-2 rounded-xl border-2 border-red-600 bg-white p-2">
      <p className={`${big ? "text-lg" : "text-sm"} font-semibold text-red-900`}>
        Free Counter {counter.id}? The patient has been attended to{counter.patient_name ? ` (${counter.patient_name})` : ""}.
      </p>
      <button type="button" autoFocus disabled={busy} onClick={() => void run()} className={`${btnDanger} ${size}`}>
        {busy ? "Freeing…" : "Yes, free it"}
      </button>
      <button type="button" disabled={busy} onClick={() => setConfirming(false)} className={`${btnGhost} ${size}`}>
        Cancel
      </button>
      {error && <p role="alert" className="basis-full text-sm font-semibold text-red-800">{error}</p>}
    </div>
  );
}

function Tile({ c, now, onChanged }: { c: CounterInfo; now: number; onChanged: () => void }) {
  const busy = c.status === "busy";
  const what = c.card?.what && c.card.what !== "not stated" ? c.card.what : (c.red_flags ?? []).map((r) => r.label_en).join(", ") || "not stated";
  return (
    <motion.li
      layout
      transition={SPRING}
      data-testid={`counter-tile-${c.id}`}
      data-status={c.status}
      className={`flex flex-col gap-2 rounded-2xl border-2 p-4 ${busy ? "border-red-600 bg-red-50 text-red-950" : "border-emerald-600 bg-emerald-50 text-emerald-950"}`}
    >
      <div className="flex items-center gap-2">
        <h3 className="text-xl font-extrabold">Counter {c.id}</h3>
        <span className={`ml-auto rounded-full px-2.5 py-0.5 text-xs font-extrabold uppercase tracking-wide text-white ${busy ? "bg-red-700" : "bg-emerald-700"}`}>
          {busy ? "Busy" : "Free"}
        </span>
      </div>
      {busy ? (
        <>
          <p className="text-lg font-bold">
            {c.patient_name ?? "Unnamed"}
            {c.age != null ? `, ${c.age} y` : ""}
          </p>
          {c.emergency_ref && <p><span className="rounded-md bg-red-700 px-2 py-0.5 font-sans text-sm font-extrabold tracking-wide text-white tnum">{c.emergency_ref}</span></p>}
          <p className="text-sm"><b>What:</b> {what}</p>
          <p className="text-sm"><b>Since:</b> {c.card?.since ?? "not stated"}</p>
          <p className="text-sm"><b>At counter:</b> <span className="tnum">{elapsed(c.assigned_at, now)}</span></p>
          <div className="mt-1 flex flex-wrap gap-2">
            <Link to={`/counter/${c.id}`} className={`${btnGhost} no-underline`}>Open counter screen</Link>
            <ReleaseButton counter={c} onDone={onChanged} />
          </div>
        </>
      ) : (
        <>
          <p className="text-base font-semibold">Free — waiting for the next emergency</p>
          <div className="mt-1">
            <Link to={`/counter/${c.id}`} className={`${btnGhost} no-underline`}>Open counter screen</Link>
          </div>
        </>
      )}
    </motion.li>
  );
}

export function CountersPanel() {
  const { data, error, reload } = useCounters();
  const now = useNow();
  const waiting = data?.waitlist ?? [];
  const busyCount = data?.counters.filter((c) => c.status === "busy").length ?? 0;
  return (
    <Card
      title={
        <span className="flex items-center gap-2">
          Emergency counters
          {data && <Badge tone={busyCount === data.counters.length && data.counters.length > 0 ? "red" : busyCount ? "amber" : "green"}>{busyCount}/{data.counters.length} busy</Badge>}
          {waiting.length > 0 && <Badge tone="red">{waiting.length} waiting</Badge>}
        </span>
      }
      className={busyCount ? "border-red-300" : ""}
    >
      {error && <div className="mb-2"><ErrorState message={error} onRetry={reload} /></div>}
      {!data ? (
        !error && <p role="status" className="text-sm text-muted">Loading counters…</p>
      ) : (
        <>
          <ul aria-label="Emergency counters" className="grid grid-cols-1 gap-3 md:grid-cols-3">
            {data.counters.map((c) => <Tile key={c.id} c={c} now={now} onChanged={reload} />)}
          </ul>
          <h3 className="mb-1 mt-4 text-sm font-bold">Waitlist ({waiting.length})</h3>
          {waiting.length === 0 ? (
            <EmptyState icon={<ShieldIcon />} title="No one is waiting for a counter" hint="When every counter is busy, patients are told to stay where they are and appear here in order." />
          ) : (
            <ol aria-label="Emergency waitlist" className="space-y-1">
              <AnimatePresence initial={false}>
                {waiting.map((w) => (
                  <motion.li key={w.session_id} layout initial={{ opacity: 0, x: -16 }} animate={{ opacity: 1, x: 0 }} exit={{ opacity: 0 }} className="flex flex-wrap items-center gap-2 rounded-lg bg-red-50 px-3 py-1.5 text-sm text-red-950">
                    <span className="grid size-6 place-items-center rounded-full bg-red-700 text-xs font-extrabold text-white tnum">{w.position}</span>
                    <span className="font-semibold">{w.patient_name ?? "Unnamed"}</span>
                    {w.emergency_ref && <span className="font-sans font-bold tnum">{w.emergency_ref}</span>}
                    <span className="ml-auto text-xs text-red-900">since {w.since_ts ? timeOf(w.since_ts) : "-"}</span>
                  </motion.li>
                ))}
              </AnimatePresence>
            </ol>
          )}
        </>
      )}
    </Card>
  );
}


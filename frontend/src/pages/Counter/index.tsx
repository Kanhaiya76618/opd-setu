// /counter/:id (desk login): the focused screen for the staff member at an emergency counter.
// Shows the patient already assigned here with the full handoff, so nobody asks them to repeat it.

import { useCallback, useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { detectLang, elapsed, ReleaseButton, useNow } from "../../components/staff/Counters";
import { AlertIcon, ShieldIcon } from "../../components/staff/icons";
import { btnGhost, Card, Connection, EmptyState, ErrorState, StaffShell } from "../../components/staff/ui";
import { api, type CounterInfo } from "../../lib/api";
import { useHospitalSocket } from "../../lib/ws";

function Field({ label, children }: { label: string; children: React.ReactNode }) {
  return (
    <div>
      <dt className="text-xs font-bold uppercase tracking-wide text-muted">{label}</dt>
      <dd className="text-xl font-semibold">{children}</dd>
    </div>
  );
}

export default function CounterScreen() {
  const { id } = useParams();
  const num = Number(id);
  const valid = Number.isInteger(num) && num > 0;
  const [counter, setCounter] = useState<CounterInfo | null>(null);
  const [error, setError] = useState<string | null>(null);
  const now = useNow(10000);

  const load = useCallback(() => {
    if (!valid) return;
    api.getCounter(num).then(
      (r) => {
        setCounter("counter" in r ? r.counter : r);
        setError(null);
      },
      (e: unknown) => setError(e instanceof Error ? e.message : "Cannot load this counter"),
    );
  }, [num, valid]);

  useEffect(() => {
    setCounter(null);
    load();
    const t = window.setInterval(() => {
      if (!document.hidden) load();
    }, 3000);
    return () => window.clearInterval(t);
  }, [load]);

  const { connected } = useHospitalSocket((ev) => {
    if (ev.type === "counter.updated" || ev.type === "redflag.alert") load();
  });

  const busy = counter?.status === "busy";
  const flags = counter?.red_flags ?? [];
  const what = counter?.card?.what && counter.card.what !== "not stated" ? counter.card.what : flags.map((r) => r.label_en).join(", ") || "not stated";
  const transcript = counter?.transcript_native ?? [];
  const lang = transcript.length ? detectLang(transcript.join(" ")) : "en";

  return (
    <StaffShell title={valid ? `Counter ${num}` : "Counter"} subtitle="Emergency counter screen" right={<Connection connected={connected} />}>
      {!valid ? (
        <ErrorState message="That is not a valid counter number." />
      ) : (
        <div className="mx-auto max-w-4xl space-y-4">
          <h2 className="text-4xl font-black sm:text-6xl" data-testid="counter-title">Counter {num}</h2>
          {error && <ErrorState message={error} onRetry={load} />}
          {!counter && !error && <p role="status" className="text-lg text-muted">Loading…</p>}
          {counter && !busy && (
            <div role="status" data-testid="counter-free" className="flex flex-col items-center gap-2 rounded-3xl border-4 border-emerald-600 bg-emerald-50 px-6 py-14 text-center text-emerald-950">
              <ShieldIcon className="size-14" />
              <p className="text-3xl font-extrabold sm:text-5xl">Free — waiting for the next emergency</p>
              <p className="text-base">This screen updates by itself the moment a patient is sent here.</p>
            </div>
          )}
          {counter && busy && (
            <>
              <section aria-label="Current emergency patient" data-testid="counter-busy" className="overflow-hidden rounded-3xl border-4 border-red-700 bg-red-50 text-red-950">
                <div className="flex flex-wrap items-center gap-3 bg-red-700 px-5 py-3 text-white">
                  <AlertIcon className="size-7" />
                  <p className="text-xl font-extrabold">Emergency patient on the way / at this counter</p>
                  {counter.emergency_ref && <span className="ml-auto rounded-lg bg-white px-3 py-1 font-sans text-3xl font-black tracking-wider text-red-800 tnum">{counter.emergency_ref}</span>}
                </div>
                <dl className="grid gap-4 p-5 sm:grid-cols-2">
                  <Field label="Name">{counter.patient_name ?? "Unnamed"}</Field>
                  <Field label="Age">{counter.age != null ? `${counter.age} years` : "not stated"}</Field>
                  <Field label="Mobile">{counter.mobile_masked ?? "not signed in"}</Field>
                  <Field label="At this counter"><span className="tnum">{elapsed(counter.assigned_at, now)}</span></Field>
                  <Field label="What">{what}</Field>
                  <Field label="Since">{counter.card?.since ?? "not stated"}</Field>
                </dl>
                {flags.length > 0 && (
                  <ul aria-label="Red flags" className="flex flex-wrap gap-2 px-5 pb-5">
                    {flags.map((f) => <li key={f.code} className="rounded-full border-2 border-red-700 bg-white px-4 py-1 text-lg font-bold">{f.label_en}</li>)}
                  </ul>
                )}
              </section>
              <Card title="What the patient told us (their own words)">
                {transcript.length === 0 ? (
                  <EmptyState title="No transcript recorded" />
                ) : (
                  <ol className="list-decimal space-y-1 pl-6 text-xl" lang={lang}>
                    {transcript.map((t, i) => <li key={i}>{t}</li>)}
                  </ol>
                )}
              </Card>
              <div className="flex flex-wrap items-center gap-3">
                <ReleaseButton big counter={counter} onDone={load} />
                <Link to="/desk" className={`${btnGhost} no-underline`}>Back to desk</Link>
              </div>
            </>
          )}
          {counter && !busy && (
            <Link to="/desk" className={`${btnGhost} no-underline`}>Back to desk</Link>
          )}
        </div>
      )}
    </StaffShell>
  );
}

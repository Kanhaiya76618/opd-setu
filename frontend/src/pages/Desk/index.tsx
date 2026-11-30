import { useCallback, useEffect, useState } from "react";
import { AnimatePresence, motion, useReducedMotion } from "motion/react";
import { Link } from "react-router-dom";
import TracePanel from "../../components/TracePanel";
import { AlertIcon, CheckIcon, DEPT_ICONS, FileTextIcon, InboxIcon, PrintIcon, RefreshIcon, ShieldIcon, VolumeIcon } from "../../components/staff/icons";
import { FillBar, SPRING } from "../../components/staff/motion";
import { playAlarm, unlockAudio } from "../../components/staff/speech";
import { Badge, btnDanger, btnGhost, Card, Connection, EmptyState, ErrorState, SkeletonRows, StaffShell, timeOf, useQueue } from "../../components/staff/ui";
import {
  api,
  DEPARTMENTS,
  EMERGENCY_COUNTER,
  LANGUAGES,
  type DepartmentId,
  type Grievance,
  type RedFlagAlert,
  type Session,
} from "../../lib/api";
import { useHospitalSocket } from "../../lib/ws";

const DEPT_IDS = Object.keys(DEPARTMENTS) as DepartmentId[];

interface Alert extends RedFlagAlert {
  session?: Session | null;
  acked?: boolean;
}

function AlertCard({ a, onAck }: { a: Alert; onAck: () => void }) {
  const s = a.session;
  const reduce = useReducedMotion();
  const [showTx, setShowTx] = useState(false);
  const transcript = a.transcript_native?.length ? a.transcript_native : (s?.intake.transcript_native ?? []);
  const flags = a.red_flags.map((r) => r.label_en).join(", ");
  const since = a.card?.since && a.card.since !== "not stated" ? a.card.since : s?.intake.duration_days != null ? `${s.intake.duration_days} day(s)` : s?.intake.complaint_text ?? "not stated";
  const acked = !!a.acked;
  const age = a.age != null ? `${a.age} y` : s?.intake.age != null ? `${s.intake.age} y` : s?.intake.age_group ?? "age unknown";
  return (
    <motion.article
      layout
      initial={{ opacity: 0, y: -48, scale: 0.94 }}
      animate={
        a.acked || reduce
          ? { opacity: 1, y: 0, scale: 1 }
          : { opacity: 1, y: 0, scale: 1, boxShadow: ["0 0 0 0 rgba(220,38,38,0.7)", "0 0 0 14px rgba(220,38,38,0)", "0 0 0 0 rgba(220,38,38,0.6)", "0 0 0 10px rgba(220,38,38,0)", "0 0 0 0 rgba(220,38,38,0)"] }
      }
      exit={{ opacity: 0, scale: 0.96 }}
      transition={{ ...SPRING, boxShadow: { duration: 2.4, times: [0, 0.3, 0.5, 0.8, 1] } }}
      className={`overflow-hidden rounded-xl border-2 ${a.acked ? "border-slate-300 bg-slate-50 text-slate-600" : "border-red-600 bg-red-50 text-red-950"}`}
    >
      <div className={`flex items-center gap-2 px-4 py-1.5 text-xs font-extrabold uppercase tracking-wider ${a.acked ? "bg-slate-200 text-slate-700" : "bg-red-700 text-white"}`}>
        {a.acked ? <CheckIcon className="size-4" /> : (
          <motion.span animate={reduce ? undefined : { rotate: [0, -14, 14, -10, 10, 0] }} transition={{ duration: 0.8, delay: 0.3 }} className="inline-flex">
            <AlertIcon className="size-4" />
          </motion.span>
        )}
        {a.acked ? "Acknowledged" : "Red flag · act now"}
        <span className="ml-auto font-sans font-medium normal-case tracking-normal tnum">{timeOf(a.ts)}</span>
      </div>
      <div className="flex items-start gap-4 p-4">
        <div className="min-w-0 flex-1 space-y-0.5 text-base leading-snug">
          <p className="text-lg font-bold">{flags}</p>
          <p><span className="text-xs font-bold uppercase text-muted">Since</span> {since} · matched “{a.red_flags.map((r) => r.matched).join("”, “")}”</p>
          <p><span className="text-xs font-bold uppercase text-muted">Who</span> {a.patient_name ?? "Unnamed"}, {age}, speaks {LANGUAGES[a.language].english}</p>
          {a.emergency_ref && (
            <p><span className="text-xs font-bold uppercase text-muted">Reference</span> <span className="rounded-md bg-red-700 px-2 py-0.5 font-sans text-base font-extrabold tracking-wide text-white tnum">{a.emergency_ref}</span></p>
          )}
          {a.mobile_masked && <p><span className="text-xs font-bold uppercase text-muted">Mobile</span> <span className="font-mono">{a.mobile_masked}</span></p>}
          <p className="font-bold">Send to {EMERGENCY_COUNTER} now</p>
          {transcript.length > 0 && (
            <div className="pt-1">
              <button type="button" className="text-sm font-semibold underline focus-visible:outline-2 focus-visible:outline-red-700" aria-expanded={showTx} onClick={() => setShowTx((v) => !v)}>
                {showTx ? "Hide" : "Show"} what the patient said ({transcript.length})
              </button>
              {showTx && (
                <ol className="mt-1 list-decimal space-y-0.5 rounded-lg bg-white/70 py-2 pl-7 pr-3 text-sm">
                  {transcript.map((t, i) => <li key={i} lang={a.language}>{t}</li>)}
                </ol>
              )}
            </div>
          )}
        </div>
        {!acked && (
          <button type="button" className={`${btnDanger} shrink-0 px-5 py-3 text-base`} onClick={onAck}>
            <CheckIcon className="size-4" /> Acknowledge
          </button>
        )}
      </div>
    </motion.article>
  );
}

function printGrievance(g: Grievance) {
  const w = window.open("", "_blank", "width=800,height=900");
  if (!w) return;
  const esc = (t: string) => t.replace(/[&<>]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;" })[c]!);
  const rows = Object.entries(g.fields).map(([k, v]) => `<tr><th>${esc(k.replace(/_/g, " "))}</th><td>${esc(String(v))}</td></tr>`).join("");
  w.document.write(`<!doctype html><html><head><meta charset="utf-8"><title>Grievance ${esc(g.id)}</title>
<style>body{font:16px/1.5 system-ui,"Noto Sans Tamil","Noto Sans Devanagari",sans-serif;max-width:700px;margin:2rem auto;color:#111}
h1{font-size:22px;border-bottom:3px solid #0f766e;padding-bottom:6px}table{border-collapse:collapse;width:100%}th,td{border:1px solid #ccc;padding:6px 10px;text-align:left;vertical-align:top}th{width:35%;background:#f3f4f6;text-transform:capitalize}
.ref{font:700 20px monospace}.draft{white-space:pre-wrap;border:1px solid #ccc;padding:12px;margin:12px 0}small{color:#555}</style></head><body>
<h1>Public grievance filing &mdash; OPD Setu</h1>
<p>Reference number: <span class="ref">${esc(g.id)}</span><br>Category: <b>${esc(g.category)}</b> &middot; Status: ${esc(g.status)} &middot; Completeness: ${Math.round(g.completeness * 100)}%<br>Date: ${esc(new Date(g.created_at).toLocaleString())}</p>
<table>${rows}</table>
${g.missing_fields.length ? `<p><b>Missing:</b> ${esc(g.missing_fields.join(", "))}</p>` : ""}
<h3>Grievance (English)</h3><div class="draft">${esc(g.draft_en)}</div>
<h3>Patient's language</h3><div class="draft">${esc(g.draft_native)}</div>
<small>OPD Setu does not diagnose or prescribe. Research prototype, not a medical device.</small>
<script>window.onload=()=>window.print()</script></body></html>`);
  w.document.close();
}

function GrievanceRow({ g }: { g: Grievance }) {
  const pct = Math.round(g.completeness * 100);
  return (
    <motion.li layout initial={{ opacity: 0, y: -10 }} animate={{ opacity: 1, y: 0 }} transition={SPRING} className="rounded-lg border border-slate-200 bg-white p-3">
      <div className="flex flex-wrap items-center gap-2">
        <span className="rounded-md bg-slate-900 px-2 py-0.5 font-mono text-sm font-bold tracking-wide text-white" title="Reference number">{g.id}</span>
        <Badge tone="blue">{g.category}</Badge>
        <Badge tone={g.status === "filed" ? "green" : "gray"}>{g.status}</Badge>
        <span className="ml-auto text-xs text-muted">{timeOf(g.created_at)}</span>
        <button type="button" className={btnGhost} onClick={() => printGrievance(g)}><PrintIcon className="size-4" /> Print</button>
      </div>
      <div className="mt-2 flex items-center gap-2">
        <div className="h-2 flex-1 overflow-hidden rounded-full bg-slate-200" role="progressbar" aria-valuenow={pct} aria-valuemin={0} aria-valuemax={100} aria-label="Completeness">
          <FillBar value={g.completeness} className={pct >= 100 ? "bg-emerald-600" : "bg-amber-600"} />
        </div>
        <span className="w-10 text-right text-xs font-semibold tnum">{pct}%</span>
      </div>
      {g.missing_fields.length > 0 ? (
        <p className="mt-1 text-sm text-amber-800">Cannot be closed yet. Missing: {g.missing_fields.join(", ")}</p>
      ) : (
        <p className="mt-1 flex items-center gap-1 text-sm text-emerald-700"><CheckIcon className="size-4" />All required details captured.</p>
      )}
      <p className="mt-1 line-clamp-2 text-sm text-slate-600">{g.draft_en}</p>
    </motion.li>
  );
}

export default function Desk() {
  const [alerts, setAlerts] = useState<Alert[]>([]);
  const [grievances, setGrievances] = useState<Grievance[] | null>(null);
  const [grievErr, setGrievErr] = useState<string | null>(null);
  const [sound, setSound] = useState(false);
  const { items, reload } = useQueue();

  const loadGrievances = useCallback(() => {
    api.listGrievances().then((g) => { setGrievances(g); setGrievErr(null); }, (e: unknown) => { setGrievErr(e instanceof Error ? e.message : "Cannot load grievances"); setGrievances((p) => p ?? []); });
  }, []);
  useEffect(loadGrievances, [loadGrievances]);

  // Alerts raised before this page was opened (or before a reload).
  useEffect(() => {
    api.listAlerts().then(
      (list) =>
        setAlerts((p) => {
          const seen = new Set(p.map((a) => `${a.session_id}|${a.ts}`));
          const older = list.filter((a) => !seen.has(`${a.session_id}|${a.ts}`)).map((a): Alert => ({ ...a, acked: !!a.ack_at }));
          older.forEach((a) =>
            api.getSession(a.session_id).then((session) => setAlerts((q) => q.map((x) => (x.session_id === a.session_id && x.ts === a.ts ? { ...x, session } : x))), () => undefined),
          );
          return [...p, ...older];
        }),
      () => undefined,
    );
  }, []);

  const { connected } = useHospitalSocket((ev) => {
    if (ev.type === "redflag.alert") {
      const alert: Alert = { ...ev.data };
      setAlerts((p) => [alert, ...p]);
      if (sound) playAlarm();
      const same = (x: Alert) => x.session_id === alert.session_id && x.ts === alert.ts;
      api.getSession(alert.session_id).then((session) => setAlerts((p) => p.map((x) => (same(x) ? { ...x, session } : x))), () => undefined);
      // The public socket omits private fields (mobile, transcript); fetch them with the staff token.
      api.listAlerts().then(
        (full) => {
          const f = full.find((x) => x.session_id === alert.session_id);
          if (f) setAlerts((p) => p.map((x) => (same(x) ? { ...x, ...f, session: x.session } : x)));
        },
        () => undefined,
      );
    } else if (ev.type === "grievance.created") {
      setGrievances((p) => [ev.data, ...(p ?? []).filter((g) => g.id !== ev.data.id)]);
    }
  });

  const ack = (a: Alert) => {
    const same = (x: Alert) => x.session_id === a.session_id && x.ts === a.ts;
    setAlerts((p) => p.map((x) => (same(x) ? { ...x, acked: true } : x)));
    api.ackAlert(a.session_id).catch(() => setAlerts((p) => p.map((x) => (same(x) ? { ...x, acked: false } : x))));
  };
  const open = alerts.filter((a) => !a.acked);
  const review = items.filter((i) => i.needs_review && i.status !== "done");

  return (
    <StaffShell
      title="Hospital desk"
      subtitle="Agents listen and propose. Rules decide. The doctor approves."
      right={
        <div className="flex items-center gap-3">
          <Connection connected={connected} />
          <button
            type="button"
            className={sound ? btnGhost : btnDanger}
            onClick={() => { unlockAudio(); setSound(true); playAlarm(); }}
          >
            <VolumeIcon className="size-4" /> {sound ? "Alarm sound on" : "Enable alarm sound"}
          </button>
        </div>
      }
    >
      <div className="space-y-4">
        <Card
          title={<span className="flex items-center gap-2">Red-flag alerts {open.length > 0 && <Badge tone="red">{open.length} open</Badge>}</span>}
          className={open.length ? "border-red-400" : ""}
        >
          {alerts.length === 0 ? (
            <EmptyState icon={<ShieldIcon />} title="No emergencies" hint={`Patients with red flags are sent to ${EMERGENCY_COUNTER} and appear here instantly, with an alarm if sound is on.`} />
          ) : (
            <motion.div layout className="space-y-2">
              <AnimatePresence initial={false}>
                {alerts.map((a) => (
                  <AlertCard key={`${a.session_id}-${a.ts}`} a={a} onAck={() => ack(a)} />
                ))}
              </AnimatePresence>
            </motion.div>
          )}
        </Card>

        <div className="grid grid-cols-1 gap-4 xl:grid-cols-[minmax(0,1.1fr)_minmax(0,1fr)]">
          <Card title="All departments" right={<button type="button" className="rounded text-xs font-semibold text-brand-700 hover:underline focus-visible:outline-2 focus-visible:outline-brand-600" onClick={reload}><RefreshIcon className="mr-1 inline size-3" />Refresh</button>}>
            <div className="grid grid-cols-2 gap-2 md:grid-cols-4">
              {DEPT_IDS.map((id) => {
                const mine = items.filter((i) => i.department === id);
                const waiting = mine.filter((i) => i.status === "waiting").length;
                const called = mine.filter((i) => i.status === "called").length;
                const Icon = DEPT_ICONS[id];
                return (
                  <Link key={id} to={`/doctor/${id}`} className="rounded-lg border border-slate-200 bg-white p-2.5 text-ink no-underline transition-all hover:-translate-y-0.5 hover:border-brand-600 hover:bg-brand-50 hover:shadow-md focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-brand-600">
                    <div className="flex items-center gap-1.5">
                      <Icon className="size-4 shrink-0 text-brand-700" />
                      <p className="truncate text-sm font-semibold">{DEPARTMENTS[id].name.replace(/ \(.*\)/, "")}</p>
                    </div>
                    <p className="text-xs text-muted">{DEPARTMENTS[id].room}</p>
                    <p className="mt-1 flex items-baseline gap-2">
                      <span className={`text-3xl font-extrabold leading-none tnum ${waiting === 0 ? "text-slate-400" : ""}`}>{waiting}</span>
                      <span className="text-xs text-muted">waiting{called ? ` · ${called} in room` : ""}</span>
                    </p>
                  </Link>
                );
              })}
            </div>
            <h3 className="mb-1 mt-4 text-sm font-bold">Needs review ({review.length})</h3>
            {review.length === 0 ? (
              <EmptyState icon={<InboxIcon />} title="Nothing flagged for review" hint="Low-confidence or rule/LLM disagreement cases land here." />
            ) : (
              <ul className="space-y-1">
                <AnimatePresence initial={false}>
                {review.map((r) => (
                  <motion.li key={r.token} layout initial={{ opacity: 0, x: -16 }} animate={{ opacity: 1, x: 0 }} exit={{ opacity: 0 }} className="flex flex-wrap items-center gap-2 rounded-lg bg-amber-50 px-3 py-1.5 text-sm">
                    <strong className="font-sans tnum">{r.token}</strong>
                    <span>{r.patient_name ?? "Patient"}</span>
                    <span className="text-muted">routed to {DEPARTMENTS[r.department].name.replace(/ \(.*\)/, "")}</span>
                    {r.summary_en && <span className="basis-full truncate text-xs text-slate-600">{r.summary_en}</span>}
                  </motion.li>
                ))}
                </AnimatePresence>
              </ul>
            )}
          </Card>

          <Card title={`Grievances (${grievances?.length ?? 0})`} right={<button type="button" className="text-xs font-semibold text-brand-700 hover:underline" onClick={loadGrievances}>Refresh</button>}>
            {grievErr && <div className="mb-2"><ErrorState message={grievErr} onRetry={loadGrievances} /></div>}
            {grievances === null ? <SkeletonRows rows={3} /> : grievances.length === 0 ? <EmptyState icon={<FileTextIcon />} title="No grievances filed yet" hint="A patient can speak a complaint at the kiosk; it appears here with a reference number." /> : <ul className="max-h-[28rem] space-y-2 overflow-y-auto">{grievances.map((g) => <GrievanceRow key={g.id} g={g} />)}</ul>}
          </Card>
        </div>

        <Card title="Agent trace" right={<span className="text-xs text-muted">Every step: agent, decision, provider, rules vs LLM, latency</span>}>
          <TracePanel maxHeight="30rem" />
        </Card>
      </div>
    </StaffShell>
  );
}

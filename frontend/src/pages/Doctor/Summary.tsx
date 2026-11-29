import { motion } from "motion/react";
import { useEffect, useState, type ReactNode } from "react";
import { api, DEPARTMENTS, type DoctorSummary, type Intake } from "../../lib/api";
import { AlertIcon, ClockIcon, FlagIcon, PlayIcon } from "../../components/staff/icons";
import { SPRING, slideIn, staggerParent } from "../../components/staff/motion";
import { Badge, Card, ClipButton, ErrorState, SkeletonRows } from "../../components/staff/ui";
import type { QueueItem, Session } from "../../lib/api";

/** Engine bookkeeping keys that are not clinical content. */
const INTERNAL_EXTRA = new Set(["channel", "consent", "consent_ts", "dept_guess", "asked", "followups_asked", "pending_field", "readback_pending"]);

/** Resolve the recorded clip for a summary line. Backend may expose extra.clips (by field) and extra.clip_ids (by turn). */
function clipFor(fields: Intake, key: string): string | null {
  const extra = fields.extra ?? {};
  for (const name of ["clips", "clip_ids", "clip_by_field"]) {
    const v = extra[name];
    if (v && typeof v === "object" && !Array.isArray(v)) {
      const id = (v as Record<string, unknown>)[key];
      if (typeof id === "string") return id;
    }
  }
  return null;
}

function clipForTurn(fields: Intake, index: number): string | null {
  const extra = fields.extra ?? {};
  for (const name of ["clip_ids", "clips", "turn_clips"]) {
    const v = extra[name];
    if (Array.isArray(v) && typeof v[index] === "string") return v[index] as string;
  }
  return null;
}

function Row({ label, clipId, children, empty }: { label: string; clipId: string | null; children: ReactNode; empty?: boolean }) {
  return (
    <motion.div variants={slideIn} className="flex items-start gap-3 border-b border-slate-100 py-2.5 last:border-0">
      <ClipButton clipId={clipId} label={`Play patient's words: ${label}`} />
      <div className="w-28 shrink-0 pt-0.5 text-xs font-semibold uppercase tracking-wide text-muted">{label}</div>
      <div className={`min-w-0 flex-1 text-base ${empty ? "text-slate-500" : "font-medium"}`}>{children}</div>
    </motion.div>
  );
}

const DURATION = (d?: number | null) => (d == null ? null : d === 1 ? "1 day" : d % 7 === 0 && d >= 14 ? `${d} days (${d / 7} weeks)` : `${d} days`);

export default function Summary({ item, session }: { item: QueueItem; session: Session | null }) {
  const [summary, setSummary] = useState<DoctorSummary | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    setSummary(null);
    setError(null);
    const ctl = new AbortController();
    api.getSummary(item.session_id, ctl.signal).then(setSummary, (e: unknown) => {
      if (!ctl.signal.aborted) setError(e instanceof Error ? e.message : "Cannot load summary");
    });
    return () => ctl.abort();
  }, [item.session_id]);

  if (error) return <ErrorState message={error} />;
  if (!summary) return <Card><SkeletonRows rows={5} /></Card>;

  const f = summary.fields;
  const triage = DEPARTMENTS[summary.department];
  const orDash = (v: ReactNode, has: boolean) => (has ? v : "Not stated");

  return (
    <div className="space-y-4">
      {summary.red_flags.length > 0 && (
        <motion.div initial={{ opacity: 0, y: -16, scale: 0.97 }} animate={{ opacity: 1, y: 0, scale: 1 }} transition={SPRING} role="alert" className="flex items-start gap-3 rounded-xl border-2 border-red-600 bg-red-50 p-3 text-red-900">
          <AlertIcon className="mt-0.5 size-6 shrink-0" />
          <div>
            <p className="font-bold">Red flags recorded</p>
            <p>{summary.red_flags.map((r) => `${r.label_en} (“${r.matched}”)`).join(" · ")}</p>
          </div>
        </motion.div>
      )}

      <Card
        title={
          <span className="flex flex-wrap items-center gap-2">
            {f.name ?? item.patient_name ?? "Patient"}
            {f.age != null && <span className="font-normal text-muted">{f.age} y{f.age_group ? ` · ${f.age_group}` : ""}</span>}
            <Badge tone="blue">{summary.token}</Badge>
            <Badge>{triage.name.replace(/ \(.*\)/, "")}</Badge>
            {item.needs_review && <Badge tone="amber">Needs review</Badge>}
          </span>
        }
        right={<span className="flex items-center gap-1.5 text-xs text-muted"><span className="inline-flex size-4 items-center justify-center rounded-full bg-brand-600 text-white"><PlayIcon className="size-2.5" /></span>plays the patient's own recording</span>}
      >
        <div className="mb-3 flex flex-wrap items-center gap-2" aria-label="Case at a glance">
          {f.severity_1to5 != null && (
            <Badge tone={f.severity_1to5 >= 4 ? "red" : f.severity_1to5 >= 3 ? "amber" : "green"}>Severity {f.severity_1to5}/5</Badge>
          )}
          {f.duration_days != null && (
            <Badge tone="blue"><ClockIcon className="size-3" />{DURATION(f.duration_days)}</Badge>
          )}
          {summary.red_flags.length > 0 ? (
            <Badge tone="red"><FlagIcon className="size-3" />{summary.red_flags.length} red flag{summary.red_flags.length > 1 ? "s" : ""}</Badge>
          ) : (
            <Badge tone="green">No red flags</Badge>
          )}
          {item.needs_review && <Badge tone="amber"><AlertIcon className="size-3" />Needs review</Badge>}
          {f.allergies.length > 0 && <Badge tone="red">Allergy: {f.allergies.join(", ")}</Badge>}
        </div>
        <p className="mb-3 rounded-lg border border-brand-100 bg-brand-50 px-3 py-2.5 text-base leading-snug">{summary.summary_en}</p>
        {session?.triage && (
          <div className="mb-2 flex flex-wrap items-center gap-2 text-sm">
            <span className="text-muted">Routing:</span>
            <Badge tone={session.triage.decided_by === "rules" ? "green" : "violet"}>
              decided by {session.triage.decided_by}
            </Badge>
            <span>{Math.round(session.triage.confidence * 100)}% confidence</span>
            {session.triage.needs_review && <Badge tone="amber">Needs review</Badge>}
            <span className="text-muted">{session.triage.reasons.join("; ")}</span>
          </div>
        )}

        <motion.div variants={staggerParent(0.06, 0.1)} initial="hidden" animate="show">
        <Row label="Complaint" clipId={clipFor(f, "complaint") ?? clipForTurn(f, 1)} empty={!f.complaint_text}>
          {orDash(
            <>
              {f.complaint_text}
              {f.body_site && <span className="text-muted"> · {f.body_site}</span>}
              {f.symptoms.length > 0 && (
                <span className="ml-2 inline-flex flex-wrap gap-1 align-middle">
                  {f.symptoms.map((s) => <Badge key={s}>{s}</Badge>)}
                </span>
              )}
            </>,
            !!f.complaint_text,
          )}
        </Row>
        <Row label="Duration" clipId={clipFor(f, "duration") ?? clipForTurn(f, 2)} empty={f.duration_days == null}>
          {DURATION(f.duration_days) ?? "Not stated"}
        </Row>
        <Row label="Severity" clipId={clipFor(f, "severity") ?? clipForTurn(f, 3)} empty={f.severity_1to5 == null}>
          {f.severity_1to5 == null ? (
            "Not stated"
          ) : (
            <span className="flex items-center gap-2">
              {f.severity_1to5} / 5
              <span className="flex gap-0.5" aria-hidden="true">
                {[1, 2, 3, 4, 5].map((n) => (
                  <motion.span key={n} initial={{ scaleX: 0 }} animate={{ scaleX: 1 }} transition={{ delay: 0.3 + n * 0.07, duration: 0.25 }} className={`h-2.5 w-5 origin-left rounded-sm ${n <= (f.severity_1to5 ?? 0) ? (f.severity_1to5! >= 4 ? "bg-red-500" : "bg-amber-500") : "bg-slate-200"}`} />
                ))}
              </span>
            </span>
          )}
        </Row>
        <Row label="Medicines" clipId={clipFor(f, "medicines") ?? clipForTurn(f, 4)} empty={f.medicines.length === 0}>
          {f.medicines.length ? f.medicines.join(", ") : "None reported"}
        </Row>
        <Row label="Allergies" clipId={clipFor(f, "allergies") ?? clipForTurn(f, 5)} empty={f.allergies.length === 0}>
          {f.allergies.length ? <span className="font-bold text-red-700">{f.allergies.join(", ")}</span> : "None reported"}
        </Row>
        {f.pregnant != null && (
          <Row label="Pregnant" clipId={clipFor(f, "pregnant")}>{f.pregnant ? "Yes" : "No"}</Row>
        )}
        {Object.entries(f.extra)
          .filter(([k, v]) => !/^clip/.test(k) && !INTERNAL_EXTRA.has(k) && (typeof v === "string" || typeof v === "number" || typeof v === "boolean"))
          .map(([k, v]) => (
            <Row key={k} label={k.replace(/_/g, " ")} clipId={clipFor(f, k)}>{String(v)}</Row>
          ))}
        </motion.div>
      </Card>

      <Card title="Patient's own words">
        {summary.transcript_native.length === 0 ? (
          <p className="text-sm text-muted">No transcript recorded.</p>
        ) : (
          <ol className="space-y-2">
            {summary.transcript_native.map((line, i) => (
              <li key={i} className="flex items-start gap-3">
                <ClipButton clipId={clipForTurn(f, i)} label={`Play recording ${i + 1}`} />
                <span className="mt-0.5 w-5 text-xs text-muted">{i + 1}</span>
                <span className="text-lg leading-snug">{line}</span>
              </li>
            ))}
          </ol>
        )}
      </Card>

      <p className="text-xs text-muted">
        Prepared by rules{item.needs_review ? " — low confidence or rule/LLM disagreement, please verify routing" : ""}. Agents
        listen and propose. Rules decide. The doctor approves.
      </p>
    </div>
  );
}

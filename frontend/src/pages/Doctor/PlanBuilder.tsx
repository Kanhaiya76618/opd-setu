import { useEffect, useState, type ReactNode } from "react";
import { api, type Language, type PlanItem, type PlanResponse, type Session } from "../../lib/api";
import { CheckIcon, MoonIcon, PlusIcon, SunIcon, SunriseIcon, TrashIcon, VolumeIcon } from "../../components/staff/icons";
import { speakText } from "../../components/staff/speech";
import { Badge, btnGhost, btnPrimary, Card } from "../../components/staff/ui";
import { doctorTitle, useStaffIdentity } from "../../lib/auth";

const blank = (): PlanItem => ({ medicine: "", dose: "", morning: true, noon: false, night: true, food: "after", days: 5 });

function Toggle({ on, onClick, label, children }: { on: boolean; onClick: () => void; label: string; children: ReactNode }) {
  return (
    <button
      type="button"
      aria-pressed={on}
      aria-label={label}
      title={label}
      onClick={onClick}
      className={`flex size-10 items-center justify-center rounded-lg border transition ${
        on ? "border-amber-500 bg-amber-100 text-amber-800" : "border-line bg-white text-slate-400 hover:bg-slate-50"
      }`}
    >
      {children}
    </button>
  );
}

export default function PlanBuilder({ session, onChanged }: { session: Session; onChanged: () => void }) {
  const [items, setItems] = useState<PlanItem[]>(session.plan.length ? session.plan : [blank()]);
  const [result, setResult] = useState<PlanResponse | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const lang: Language = session.language;
  const submitted = result !== null || session.plan.length > 0;
  const instructions = result?.instructions_native ?? session.instructions_native ?? null;
  const tb = session.teachback;
  const { doctor } = useStaffIdentity();
  const approver = session.approved_by?.name ?? doctor?.name ?? null;

  // Poll for the teach-back result once the plan is sent.
  useEffect(() => {
    if (!submitted || tb) return;
    const t = window.setInterval(onChanged, 3000);
    return () => window.clearInterval(t);
  }, [submitted, tb, onChanged]);

  const update = (i: number, patch: Partial<PlanItem>) =>
    setItems((prev) => prev.map((it, j) => (j === i ? { ...it, ...patch } : it)));
  const valid = items.length > 0 && items.every((it) => it.medicine.trim() && (it.morning || it.noon || it.night) && it.days > 0);

  const submit = async () => {
    setBusy(true);
    setError(null);
    try {
      setResult(await api.submitPlan(session.id, items.map((it) => ({ ...it, medicine: it.medicine.trim(), dose: it.dose.trim() }))));
      onChanged();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Could not save the plan");
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="space-y-4">
      <Card title="Prescription" right={<span className="text-xs text-muted">Doctor approves every line</span>}>
        <p className="mb-3 rounded-lg bg-clinical-50 px-3 py-2 text-sm text-clinical-700">
          You decide the treatment. The AI does not prescribe; it only turns your approved plan into the patient's language.
        </p>
        <div className="space-y-2">
          <div className="hidden grid-cols-[1.6fr_1fr_auto_auto_1fr_5rem_2rem] gap-2 px-1 text-xs font-semibold uppercase text-muted md:grid">
            <span>Medicine</span><span>Dose</span><span>Morn · Noon · Night</span><span>Food</span><span>Days</span><span />
          </div>
          {items.map((it, i) => (
            <div key={i} className="grid grid-cols-2 items-center gap-2 rounded-lg bg-slate-50 p-2 md:grid-cols-[minmax(0,1.6fr)_minmax(0,1fr)_8.5rem_minmax(0,1fr)_4.5rem_2rem] md:bg-transparent md:p-0">
              <input aria-label="Medicine" placeholder="e.g. Paracetamol 500 mg" value={it.medicine} onChange={(e) => update(i, { medicine: e.target.value })} className="col-span-2 rounded-lg border border-line px-3 py-2 md:col-span-1" />
              <input aria-label="Dose" placeholder="1 tablet" value={it.dose} onChange={(e) => update(i, { dose: e.target.value })} className="rounded-lg border border-line px-3 py-2" />
              <div className="col-span-1 flex gap-1.5">
                <Toggle on={it.morning} label="Morning" onClick={() => update(i, { morning: !it.morning })}><SunriseIcon className="size-5" /></Toggle>
                <Toggle on={it.noon} label="Noon" onClick={() => update(i, { noon: !it.noon })}><SunIcon className="size-5" /></Toggle>
                <Toggle on={it.night} label="Night" onClick={() => update(i, { night: !it.night })}><MoonIcon className="size-5" /></Toggle>
              </div>
              <select aria-label="Food" value={it.food} onChange={(e) => update(i, { food: e.target.value as PlanItem["food"] })} className="rounded-lg border border-line px-2 py-2">
                <option value="before">Before food</option>
                <option value="after">After food</option>
                <option value="any">Any time</option>
              </select>
              <input aria-label="Days" type="number" min={1} max={90} value={it.days} onChange={(e) => update(i, { days: Math.max(1, Number(e.target.value) || 1) })} className="rounded-lg border border-line px-2 py-2" />
              <button type="button" aria-label="Remove medicine" onClick={() => setItems((p) => p.filter((_, j) => j !== i))} disabled={items.length === 1} className="flex size-8 items-center justify-center rounded-lg text-slate-500 hover:bg-red-50 hover:text-red-700 disabled:opacity-30">
                <TrashIcon className="size-4" />
              </button>
            </div>
          ))}
        </div>
        <div className="mt-3 flex flex-wrap gap-2">
          <button type="button" className={btnGhost} onClick={() => setItems((p) => [...p, blank()])}><PlusIcon className="size-4" /> Add medicine</button>
          <button type="button" className={btnPrimary} disabled={!valid || busy} onClick={() => void submit()}>
            {busy ? "Saving…" : "Approve and send to patient"}
          </button>
        </div>
        {error && <p role="alert" className="mt-2 text-sm text-danger-700">{error}</p>}
      </Card>

      {instructions && (
        <Card
          title="Instructions given to the patient"
          right={<button type="button" className={btnGhost} onClick={() => void speakText(instructions, lang)}><VolumeIcon className="size-4" /> Play</button>}
        >
          {approver && <p data-testid="approved-by" className="mb-2 inline-flex rounded-full bg-emerald-100 px-3 py-1 text-sm font-bold text-emerald-800">Approved by {doctorTitle(approver)}</p>}
          <p lang={lang} className="whitespace-pre-line text-lg">{instructions}</p>
          {result?.instructions_en && <p className="mt-2 whitespace-pre-line border-t border-slate-100 pt-2 text-sm text-slate-600">{result.instructions_en}</p>}
        </Card>
      )}

      {submitted && (
        <Card title="Teach-back">
          {!tb ? (
            <p className="flex items-center gap-2 text-sm text-muted"><span className="size-2 animate-pulse rounded-full bg-amber-500" /> Waiting for the patient to answer “when will you take this tablet?”</p>
          ) : tb.passed ? (
            <p className="flex items-center gap-2 font-semibold text-emerald-700"><CheckIcon className="size-5" /> Patient understood (attempt {tb.attempts}).</p>
          ) : (
            <div className="text-amber-900">
              <p className="font-semibold">Patient did not repeat the plan correctly after {tb.attempts} attempt(s). Please explain again.</p>
              <ul className="mt-1 flex flex-wrap gap-1">{tb.mismatches.map((m) => <Badge key={m} tone="amber">{m}</Badge>)}</ul>
            </div>
          )}
        </Card>
      )}
    </div>
  );
}

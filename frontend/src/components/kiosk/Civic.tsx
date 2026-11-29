// Civic offers while waiting: scheme eligibility and voice feedback / grievance.

import { useEffect, useRef, useState } from "react";
import { api, ApiError, type EligibilityResult, type Grievance, type Language, type Session } from "../../lib/api";
import HoldToTalk from "../HoldToTalk";
import { Bi, BigButton, YesNoButtons } from "./Screens";
import { ArrowLeftIcon, ChatIcon, CheckIcon, DocIcon, PrinterIcon, ShieldIcon } from "./icons";
import { ELIGIBILITY_QUESTIONS, S, SERVER_DOWN, grievanceFieldLabel, grievanceFieldQuestion, parseNumber, parseYesNo } from "./i18n";
import type { Voice } from "./useVoice";

export function CivicOffers({ lang, onPick }: { lang: Language; onPick: (k: "eligibility" | "feedback") => void }) {
  const card = "kiosk-rise flex min-h-32 flex-1 items-center gap-4 rounded-3xl border-2 border-brand-600 bg-white p-5 text-left shadow-sm transition hover:bg-brand-50 active:scale-95";
  return (
    <section className="w-full">
      <h2 className="mb-3 text-center text-xl font-semibold text-muted">
        <Bi text={S.whileWait} lang={lang} />
      </h2>
      <div className="flex flex-col gap-4 sm:flex-row">
        <button type="button" className={card} onClick={() => onPick("eligibility")}>
          <span className="grid size-16 shrink-0 place-items-center rounded-2xl bg-brand-100 text-brand-800"><ShieldIcon className="size-10" /></span>
          <Bi text={S.schemeCard} lang={lang} className="text-2xl font-bold" />
        </button>
        <button type="button" className={card} onClick={() => onPick("feedback")}>
          <span className="grid size-16 shrink-0 place-items-center rounded-2xl bg-brand-100 text-brand-800"><ChatIcon className="size-10" /></span>
          <Bi text={S.feedbackCard} lang={lang} className="text-2xl font-bold" />
        </button>
      </div>
    </section>
  );
}

function BackBar({ lang, onClose }: { lang: Language; onClose: () => void }) {
  return (
    <button type="button" onClick={onClose} className="inline-flex items-center gap-2 self-start rounded-xl border-2 border-line px-4 py-2 text-lg font-semibold">
      <ArrowLeftIcon className="size-5" /> {S.back[lang]}
    </button>
  );
}

function errText(e: unknown, lang: Language): string {
  return e instanceof ApiError && e.message ? e.message : SERVER_DOWN[lang];
}

// ---------------------------------------------------------------------------- eligibility

export function EligibilityFlow({ session, voice, onClose }: { session: Session; voice: Voice; onClose: () => void }) {
  const lang = session.language;
  const [idx, setIdx] = useState(0);
  const [answers, setAnswers] = useState<Record<string, unknown>>({});
  const [result, setResult] = useState<EligibilityResult | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [num, setNum] = useState("");
  const q = ELIGIBILITY_QUESTIONS[idx];
  const answersRef = useRef(answers);
  answersRef.current = answers;

  const record = async (value: unknown) => {
    const next = { ...answersRef.current, [q.key]: value };
    setAnswers(next);
    setNum("");
    voice.setCaption("");
    voice.setNotice(null);
    if (idx + 1 < ELIGIBILITY_QUESTIONS.length) {
      setIdx(idx + 1);
      return;
    }
    voice.setState("processing");
    try {
      const r = await api.checkEligibility(next, session.id);
      setResult(r);
    } catch (e) {
      setError(errText(e, lang));
    }
    voice.setState("idle");
  };

  const handleText = (text: string) => {
    if (q.type === "yes_no") {
      const v = parseYesNo(text);
      if (v === null) return voice.setNotice(S.yes[lang] + " / " + S.no[lang] + "?");
      void record(v);
    } else {
      const n = parseNumber(text);
      if (n === null) return voice.setNotice(S.typePlaceholder[lang] + " (123)");
      void record(n);
    }
  };

  // Ask each question aloud, then listen.
  useEffect(() => {
    if (result || !q) return;
    let live = true;
    void (async () => {
      if (!(await voice.say(q.text[lang]))) return;
      if (!live) return;
      const r = await voice.listenOnce(true);
      if (r && live) handleText(r.text);
    })();
    return () => {
      live = false;
      voice.halt();
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [idx, !!result]);

  // Speak the verdict.
  useEffect(() => {
    if (!result) return;
    void voice.say(result.next_steps_native || S.askDesk[lang]);
    return () => voice.halt();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [result]);

  if (result) {
    const verdict = result.likely_eligible === true ? S.likelyYes : result.likely_eligible === false ? S.likelyNo : S.likelyMaybe;
    const tone = result.likely_eligible === true ? "bg-emerald-600" : result.likely_eligible === false ? "bg-slate-600" : "bg-amber-600";
    return (
      <div className="flex w-full flex-col items-center gap-5">
        <BackBar lang={lang} onClose={onClose} />
        <div className={`kiosk-pop w-full rounded-3xl px-6 py-6 text-center text-white ${tone}`}>
          <p className="text-lg font-semibold opacity-90">{result.scheme}</p>
          <Bi text={verdict} lang={lang} className="text-3xl font-bold" enClass="text-lg opacity-90" />
        </div>
        <p lang={lang} className="w-full rounded-2xl bg-surface px-5 py-4 text-2xl leading-relaxed">{result.next_steps_native}</p>
        {lang !== "en" && <p className="w-full text-lg text-muted">{result.next_steps_en}</p>}
        {result.reasons.length > 0 && (
          <ul className="w-full list-disc space-y-1 pl-6 text-lg text-muted">
            {result.reasons.map((r) => <li key={r}>{r}</li>)}
          </ul>
        )}
        <p className="flex w-full items-start gap-3 rounded-2xl border-2 border-amber-500 bg-amber-50 px-5 py-4 text-amber-900">
          <ShieldIcon className="mt-1 size-7 shrink-0" />
          <span><span lang={lang} className="block text-xl font-semibold">{S.schemeNote[lang]}</span>{lang !== "en" && <span className="block text-base">{S.schemeNote.en}</span>}</span>
        </p>
        <BigButton tone="neutral" onClick={onClose}><Bi text={S.done} lang={lang} /></BigButton>
      </div>
    );
  }

  return (
    <div className="flex w-full flex-col items-center gap-5">
      <BackBar lang={lang} onClose={onClose} />
      <p className="text-base text-muted">{idx + 1} / {ELIGIBILITY_QUESTIONS.length}</p>
      <section className="kiosk-rise w-full rounded-3xl border-2 border-brand-100 bg-brand-50 px-6 py-7 text-center">
        <p lang={lang} className="text-3xl font-semibold text-brand-800">{q.text[lang]}</p>
        {lang !== "en" && <p className="mt-2 text-lg text-muted">{q.text.en}</p>}
      </section>
      {error && <p role="alert" className="w-full rounded-2xl border-2 border-red-700 bg-red-50 px-5 py-3 text-lg text-red-800">{error}</p>}
      {q.type === "yes_no" ? (
        <YesNoButtons lang={lang} variant="yesno" onYes={() => void record(true)} onNo={() => void record(false)} />
      ) : (
        <form className="flex w-full max-w-md gap-3" onSubmit={(e) => { e.preventDefault(); const n = parseNumber(num); if (n !== null) void record(n); }}>
          <input inputMode="numeric" value={num} onChange={(e) => setNum(e.target.value)} aria-label={q.text.en} className="min-w-0 flex-1 rounded-2xl border-2 border-slate-400 px-5 py-4 text-center text-4xl" />
          <button type="submit" className="rounded-2xl bg-brand-700 px-8 text-2xl font-bold text-white"><CheckIcon className="size-8" /></button>
        </form>
      )}
      <HoldToTalk lang={lang} state={voice.state} level={voice.level} caption={voice.caption} notice={voice.notice} compact
        onStart={() => void voice.listenOnce(false).then((r) => r && handleText(r.text))} onStop={voice.stop} onType={handleText} />
    </div>
  );
}

// ---------------------------------------------------------------------------- feedback

function printGrievance(g: Grievance, lang: Language) {
  const w = window.open("", "_blank", "width=800,height=900");
  if (!w) return;
  const esc = (s: string) => s.replace(/[&<>]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;" })[c] ?? c);
  w.document.write(`<!doctype html><html lang="${lang}"><head><meta charset="utf-8"><title>${esc(g.id)}</title>
<style>body{font-family:'Noto Sans','Noto Sans Tamil','Noto Sans Devanagari',system-ui,sans-serif;max-width:720px;margin:2rem auto;line-height:1.7}
h1{font-size:1.4rem}.ref{font-size:2rem;font-weight:800;letter-spacing:.05em}pre{white-space:pre-wrap;font:inherit;border:1px solid #999;padding:1rem}small{color:#444}</style></head><body>
<h1>OPD Setu: complaint / feedback</h1><p>Reference number</p><p class="ref">${esc(g.id)}</p>
<p>Category: ${esc(g.category)} &middot; Completeness: ${Math.round(g.completeness * 100)}% &middot; Status: ${esc(g.status)}</p>
<h2>${lang === "en" ? "Complaint" : "புகார் / शिकायत"}</h2><pre>${esc(g.draft_native || g.draft_en)}</pre>
${g.draft_native && lang !== "en" ? `<h2>English</h2><pre>${esc(g.draft_en)}</pre>` : ""}
<small>${esc(new Date(g.created_at).toLocaleString())}. OPD Setu does not diagnose or prescribe. Research prototype, not a medical device.</small>
<script>window.onload=()=>window.print()</script></body></html>`);
  w.document.close();
}

export function FeedbackFlow({ session, voice, onClose }: { session: Session; voice: Voice; onClose: () => void }) {
  const lang = session.language;
  const [phase, setPhase] = useState<"ask" | "follow" | "result">("ask");
  const [first, setFirst] = useState("");
  const [g, setG] = useState<Grievance | null>(null);
  const [fi, setFi] = useState(0);
  const [extra, setExtra] = useState<string[]>([]);
  const [error, setError] = useState<string | null>(null);
  const missing = (g?.missing_fields ?? []).slice(0, 4);

  const file = async (text: string, final: boolean) => {
    voice.setState("processing");
    setError(null);
    try {
      const res = await api.fileGrievance(text, lang, session.id);
      setG(res);
      if (!final && res.missing_fields.length > 0) { setFi(0); setPhase("follow"); }
      else setPhase("result");
    } catch (e) {
      setError(errText(e, lang));
    }
    voice.setState("idle");
  };

  const onAnswer = (text: string) => {
    voice.setCaption("");
    if (phase === "ask") {
      setFirst(text);
      void file(text, false);
    } else if (phase === "follow") {
      const next = [...extra, `${missing[fi].replace(/_/g, " ")}: ${text}`];
      setExtra(next);
      if (fi + 1 < missing.length) setFi(fi + 1);
      else void file([first, ...next].join("\n"), true);
    }
  };
  const skip = () => {
    if (fi + 1 < missing.length) setFi(fi + 1);
    else void file([first, ...extra].join("\n"), true);
  };

  const question = phase === "ask" ? S.feedbackAsk[lang] : phase === "follow" && missing[fi] ? grievanceFieldQuestion(missing[fi], lang) : "";
  useEffect(() => {
    if (!question) return;
    let live = true;
    void (async () => {
      if (!(await voice.say(question))) return;
      if (!live) return;
      const r = await voice.listenOnce(true);
      if (r && live) onAnswer(r.text);
    })();
    return () => { live = false; voice.halt(); };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [phase, fi]);

  useEffect(() => {
    if (phase !== "result" || !g) return;
    void voice.say(`${S.feedbackDone[lang]} ${g.id}`);
    return () => voice.halt();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [phase]);

  if (phase === "result" && g) {
    const pct = Math.round(g.completeness * 100);
    const filled = Object.keys(g.fields);
    return (
      <div className="flex w-full flex-col items-center gap-5">
        <BackBar lang={lang} onClose={onClose} />
        <div className="kiosk-pop w-full rounded-3xl bg-emerald-600 px-6 py-6 text-center text-white">
          <Bi text={S.filed} lang={lang} className="text-2xl font-bold" enClass="text-base opacity-90" />
          <p className="mt-2 text-lg">{S.reference[lang]}</p>
          <p className="text-5xl font-black tracking-wider" aria-label={`Reference ${g.id}`}>{g.id}</p>
        </div>
        <div className="w-full">
          <p className="mb-1 flex justify-between text-lg font-semibold"><span lang={lang}>{S.completeness[lang]}</span><span>{pct}%</span></p>
          <div className="h-4 overflow-hidden rounded-full bg-slate-200"><div className="h-full rounded-full bg-brand-600 transition-all" style={{ width: `${pct}%` }} /></div>
        </div>
        <ul className="w-full space-y-2 text-xl">
          {filled.map((k) => <li key={k} lang={lang} className="flex items-center gap-3"><CheckIcon className="size-6 shrink-0 text-emerald-700" />{grievanceFieldLabel(k, lang)}</li>)}
          {g.missing_fields.map((k) => <li key={k} lang={lang} className="flex items-center gap-3 text-amber-900"><span className="size-6 shrink-0 rounded-full border-2 border-amber-700" />{grievanceFieldLabel(k, lang)} <span className="text-base">({S.stillNeeded[lang]})</span></li>)}
        </ul>
        <p lang={lang} className="w-full whitespace-pre-wrap rounded-2xl bg-surface px-5 py-4 text-xl"><DocIcon className="mr-2 inline size-6" />{g.draft_native || g.draft_en}</p>
        <div className="flex w-full flex-col gap-3 sm:flex-row">
          <BigButton tone="yes" onClick={() => printGrievance(g, lang)} icon={<PrinterIcon className="size-9" />}><Bi text={S.print} lang={lang} enClass="text-base text-white/80" /></BigButton>
          <BigButton tone="neutral" onClick={onClose}><Bi text={S.done} lang={lang} /></BigButton>
        </div>
      </div>
    );
  }

  return (
    <div className="flex w-full flex-col items-center gap-5">
      <BackBar lang={lang} onClose={onClose} />
      {phase === "follow" && <p lang={lang} className="text-lg text-muted">{S.feedbackMissing[lang]}</p>}
      <section className="kiosk-rise w-full rounded-3xl border-2 border-brand-100 bg-brand-50 px-6 py-7 text-center">
        <p lang={lang} className="text-3xl font-semibold text-brand-800">{question}</p>
      </section>
      {error && <p role="alert" className="w-full rounded-2xl border-2 border-red-700 bg-red-50 px-5 py-3 text-lg text-red-800">{error}</p>}
      <HoldToTalk lang={lang} state={voice.state} level={voice.level} caption={voice.caption} notice={voice.notice} compact
        onStart={() => void voice.listenOnce(false).then((r) => r && onAnswer(r.text))} onStop={voice.stop} onType={onAnswer} />
      {phase === "follow" && <BigButton tone="neutral" onClick={skip}><Bi text={S.skip} lang={lang} /></BigButton>}
    </div>
  );
}

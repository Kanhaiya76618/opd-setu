// Presentational screens for the kiosk stages. All state lives in pages/Kiosk/index.tsx.

import type { ReactNode } from "react";
import { DEPARTMENTS, EMERGENCY_COUNTER, type Language, type PlanItem, type Session } from "../../lib/api";
import {
  AlertIcon,
  AllergyIcon,
  ArrowRightIcon,
  CalendarIcon,
  ChatIcon,
  CheckIcon,
  CrossIcon,
  DeptIcon,
  GaugeIcon,
  MoonIcon,
  PencilIcon,
  PersonIcon,
  PillIcon,
  PlateIcon,
  SnailIcon,
  SpeakerIcon,
  SpeakerOffIcon,
  SunIcon,
  SunriseIcon,
  ShieldIcon,
} from "./icons";
import { DEPT_NATIVE, STAGE_LABELS, S, roomLabel, type L3 } from "./i18n";

/** Bilingual label: native large, English small (only when the language is not English). */
export function Bi({ text, lang, className = "", enClass = "text-base text-muted" }: { text: L3; lang: Language; className?: string; enClass?: string }) {
  return (
    <span className="block">
      <span lang={lang} className={className}>
        {text[lang]}
      </span>
      {lang !== "en" && <span className={`block ${enClass}`}>{text.en}</span>}
    </span>
  );
}

// ---------------------------------------------------------------------------- prompt

export function PromptCard({
  session,
  onReplay,
  speaking,
}: {
  session: Session;
  onReplay: () => void;
  speaking: boolean;
}) {
  const lang = session.language;
  return (
    <section className="kiosk-rise w-full rounded-[2rem] border-2 border-brand-100 bg-brand-50 px-6 py-8 text-center shadow-sm sm:px-10">
      <p lang={lang} className="text-3xl font-semibold leading-snug text-brand-800 sm:text-4xl">
        {session.prompt.text_native}
      </p>
      {lang !== "en" && <p className="mt-3 text-lg text-muted">{session.prompt.text_en}</p>}
      <button
        type="button"
        onClick={onReplay}
        className="mt-5 inline-flex min-h-16 items-center gap-2 rounded-full border-2 border-brand-600 bg-white px-6 py-3 text-xl font-semibold text-brand-700 transition-colors hover:bg-brand-100"
      >
        <SpeakerIcon className={`size-7 ${speaking ? "kiosk-breathe" : ""}`} />
        {S.hearAgain[lang]}
      </button>
    </section>
  );
}

const SPEAK_STEPS = ["consent", "name", "complaint", "followups"];

/** Speak → Check → Token. The first stage also shows fine-grained dots for the questions. */
export function StageProgress({ stage, lang }: { stage: string; lang: Language }) {
  const current = stage === "readback" ? 1 : SPEAK_STEPS.includes(stage) ? 0 : 2;
  const sub = SPEAK_STEPS.indexOf(stage);
  const items = [STAGE_LABELS.speak, STAGE_LABELS.check, STAGE_LABELS.token];
  return (
    <nav aria-label="Progress" className="w-full max-w-xl">
      <ol className="flex items-start">
        {items.map((l, i) => {
          const done = i < current;
          const now = i === current;
          return (
            <li key={l.en} className="relative flex flex-1 flex-col items-center gap-1" aria-current={now ? "step" : undefined}>
              {i > 0 && (
                <span
                  aria-hidden="true"
                  className={`absolute right-1/2 top-5 h-1.5 w-full -translate-y-1/2 rounded-full ${i <= current ? "bg-brand-700" : "bg-slate-300"}`}
                />
              )}
              <span
                className={`relative z-10 grid size-10 place-items-center rounded-full border-4 text-lg font-black transition-colors duration-300 ${
                  done
                    ? "border-brand-700 bg-brand-700 text-white"
                    : now
                      ? "border-brand-700 bg-white text-brand-800 ring-4 ring-brand-100"
                      : "border-slate-400 bg-white text-slate-600"
                }`}
              >
                {done ? <CheckIcon className="size-6" strokeWidth={3} /> : i + 1}
              </span>
              <span lang={lang} className={`text-lg leading-tight ${now ? "font-bold text-brand-800" : "font-medium text-slate-700"}`}>
                {l[lang]}
              </span>
              {lang !== "en" && <span className="-mt-1 text-sm text-slate-600">{l.en}</span>}
              {now && i === 0 && sub >= 0 && (
                <span className="mt-1 flex gap-1.5" aria-label={`Step ${sub + 1} of ${SPEAK_STEPS.length}`}>
                  {SPEAK_STEPS.map((x, k) => (
                    <span key={x} className={`h-2 rounded-full transition-all duration-300 ${k <= sub ? "w-5 bg-brand-700" : "w-2.5 bg-slate-300"}`} />
                  ))}
                </span>
              )}
            </li>
          );
        })}
      </ol>
    </nav>
  );
}

// ---------------------------------------------------------------------------- answers

export function BigButton({
  onClick,
  tone,
  icon,
  children,
  disabled,
}: {
  onClick: () => void;
  tone: "yes" | "no" | "neutral";
  icon?: ReactNode;
  children: ReactNode;
  disabled?: boolean;
}) {
  const colours =
    tone === "yes"
      ? "bg-brand-700 text-white hover:bg-brand-600 border-brand-800"
      : tone === "no"
        ? "bg-white text-red-800 border-red-700 hover:bg-red-50"
        : "bg-white text-brand-800 border-brand-600 hover:bg-brand-50";
  return (
    <button
      type="button"
      onClick={onClick}
      disabled={disabled}
      className={`flex min-h-20 flex-1 items-center justify-center gap-3 rounded-3xl border-4 px-6 py-4 text-3xl font-bold shadow-md transition active:scale-[.97] disabled:opacity-50 ${colours}`}
    >
      {icon}
      <span className="text-left leading-tight">{children}</span>
    </button>
  );
}

export function YesNoButtons({
  lang,
  onYes,
  onNo,
  variant,
  disabled,
}: {
  lang: Language;
  onYes: () => void;
  onNo: () => void;
  variant: "confirm" | "yesno";
  disabled?: boolean;
}) {
  const yes = variant === "confirm" ? S.correct : S.yes;
  const no = variant === "confirm" ? S.change : S.no;
  return (
    <div className="flex w-full max-w-2xl flex-col gap-4 sm:flex-row">
      <BigButton tone="yes" onClick={onYes} disabled={disabled} icon={<CheckIcon className="size-10 shrink-0" />}>
        <Bi text={yes} lang={lang} enClass="text-lg font-medium text-white/80" />
      </BigButton>
      <BigButton
        tone="no"
        onClick={onNo}
        disabled={disabled}
        icon={variant === "confirm" ? <PencilIcon className="size-9 shrink-0" /> : <CrossIcon className="size-10 shrink-0" />}
      >
        <Bi text={no} lang={lang} enClass="text-lg font-medium text-red-700/80" />
      </BigButton>
    </div>
  );
}

export function ChoiceButtons({ choices, onPick, disabled }: { choices: string[]; onPick: (c: string) => void; disabled?: boolean }) {
  return (
    <div className="grid w-full max-w-2xl grid-cols-1 gap-3 sm:grid-cols-2">
      {choices.map((c) => (
        <BigButton key={c} tone="neutral" onClick={() => onPick(c)} disabled={disabled}>
          {c}
        </BigButton>
      ))}
    </div>
  );
}

// ---------------------------------------------------------------------------- read-back

export function ReadbackCard({ session }: { session: Session }) {
  const lang = session.language;
  const i = session.intake;
  const rows: { icon: ReactNode; label: L3; value: string }[] = [];
  if (i.name) rows.push({ icon: <PersonIcon />, label: S.name, value: i.name });
  if (i.age != null) rows.push({ icon: <CalendarIcon />, label: S.age, value: String(i.age) });
  const problem = i.complaint_text || i.symptoms.join(", ");
  if (problem) rows.push({ icon: <ChatIcon />, label: S.problem, value: problem });
  if (i.duration_days != null) rows.push({ icon: <CalendarIcon />, label: S.duration, value: `${i.duration_days} ${S.days[lang]}` });
  if (i.severity_1to5 != null) rows.push({ icon: <GaugeIcon />, label: S.severity, value: `${i.severity_1to5} / 5` });
  rows.push({ icon: <PillIcon />, label: S.medicines, value: i.medicines.length ? i.medicines.join(", ") : S.none[lang] });
  rows.push({ icon: <AllergyIcon />, label: S.allergies, value: i.allergies.length ? i.allergies.join(", ") : S.none[lang] });
  return (
    <section className="kiosk-rise w-full rounded-3xl border-2 border-line bg-white p-5 shadow-sm sm:p-7" aria-label={S.readbackTitle.en}>
      <h2 className="mb-4 text-center text-xl font-semibold text-muted">
        <span lang={lang}>{S.readbackTitle[lang]}</span>
        {lang !== "en" && <span className="ml-2 text-base font-normal">· {S.readbackTitle.en}</span>}
      </h2>
      <ul className="grid gap-3 sm:grid-cols-2">
        {rows.map((r, n) => (
          <li key={r.label.en} style={{ animationDelay: `${n * 50}ms` }} className="kiosk-rise flex items-center gap-4 rounded-2xl border border-line bg-surface px-4 py-3">
            <span className="grid size-14 shrink-0 place-items-center rounded-2xl bg-brand-100 text-brand-800 [&>svg]:size-8">{r.icon}</span>
            <span className="min-w-0">
              <span className="block text-lg font-medium text-muted" lang={lang}>
                {r.label[lang]}
              </span>
              <span className="block break-words text-2xl font-semibold leading-snug" lang={lang}>
                {r.value}
              </span>
            </span>
          </li>
        ))}
      </ul>
    </section>
  );
}

// ---------------------------------------------------------------------------- emergency

export function EmergencyScreen({
  session,
  alarmOn,
  onMute,
  onRestart,
}: {
  session: Session;
  alarmOn: boolean;
  onMute: () => void;
  onRestart: () => void;
}) {
  const lang = session.language;
  const flags = session.triage?.red_flags ?? [];
  return (
    <div role="alertdialog" aria-label="Emergency" className="kiosk-flash fixed inset-0 z-50 flex flex-col items-center overflow-y-auto bg-red-800 px-5 py-8 text-center text-white">
      <div className="my-auto flex w-full max-w-3xl flex-col items-center gap-5">
        <span className="kiosk-pop grid size-32 shrink-0 place-items-center rounded-full bg-white text-red-800 shadow-2xl sm:size-40">
          <AlertIcon className="size-20 sm:size-24" strokeWidth={1.8} />
        </span>
        <h1 lang={lang} className="max-w-full text-4xl font-black leading-tight sm:text-7xl">
          {S.emergencyHead[lang]}
        </h1>
        {lang !== "en" && <p className="text-3xl font-bold sm:text-4xl">{S.emergencyHead.en}</p>}
        <div className="flex w-full flex-col items-center gap-2 rounded-[2rem] bg-white px-6 py-6 text-red-900 shadow-2xl">
          <ArrowRightIcon className="size-12 rotate-90" strokeWidth={2.4} />
          <p className="text-4xl font-black leading-tight sm:text-6xl">{EMERGENCY_COUNTER}</p>
        </div>
        <p lang={lang} className="max-w-2xl text-2xl font-semibold leading-snug sm:text-3xl">
          {S.emergencySub[lang]}
        </p>
        {lang !== "en" && <p className="-mt-3 text-xl text-white/90">{S.emergencySub.en}</p>}
        {flags.length > 0 && (
          <ul className="flex flex-wrap justify-center gap-2">
            {flags.map((f) => (
              <li key={f.code} lang={lang} className="rounded-full border-2 border-white/70 bg-white/15 px-5 py-2 text-xl font-semibold">
                {lang === "en" ? f.label_en : f.label_native}
              </li>
            ))}
          </ul>
        )}
        <div className="mt-2 flex flex-wrap justify-center gap-3">
          {alarmOn && (
            <button type="button" onClick={onMute} className="inline-flex min-h-16 items-center gap-2 rounded-2xl border-2 border-white px-6 py-3 text-xl font-semibold">
              <SpeakerOffIcon className="size-6" />
              {S.muteAlarm.en}
            </button>
          )}
          <button type="button" onClick={onRestart} className="min-h-16 rounded-2xl border-2 border-white/70 px-6 py-3 text-xl font-semibold text-white">
            {S.newPatient.en}
          </button>
        </div>
      </div>
    </div>
  );
}

// ---------------------------------------------------------------------------- token

export function TokenScreen({ session, children }: { session: Session; children?: ReactNode }) {
  const lang = session.language;
  const token = session.token;
  if (!token) return null;
  const called = token.status === "called";
  const dept = DEPARTMENTS[token.department];
  const names = DEPT_NATIVE[token.department];
  return (
    <div className="flex w-full flex-col items-center gap-6">
      <section
        className={`kiosk-pop w-full overflow-hidden rounded-[2rem] border-4 text-center shadow-lg ${
          called ? "border-emerald-600 bg-emerald-50" : "border-brand-700 bg-white"
        }`}
      >
        <div className={`px-4 py-4 text-2xl font-semibold ${called ? "bg-emerald-700 text-white" : "bg-brand-700 text-white"}`}>
          {called ? (
            <>
              <span lang={lang}>{S.yourTurn[lang]}</span>
              {lang !== "en" && <span className="ml-2 text-lg font-normal opacity-95">· {S.yourTurn.en}</span>}
            </>
          ) : (
            <>
              <span lang={lang}>{S.yourToken[lang]}</span>
              {lang !== "en" && <span className="ml-2 text-lg font-normal opacity-95">· {S.yourToken.en}</span>}
            </>
          )}
        </div>
        <p className="py-6 text-[22vw] font-black leading-none tracking-wider text-brand-800 tabular-nums sm:text-[10rem]" aria-label={`Token ${token.token}`}>
          {token.token}
        </p>
        <div className="mx-4 mb-6 flex flex-col items-center justify-center gap-4 rounded-3xl bg-surface px-5 py-5 sm:flex-row sm:gap-8">
          <span className="grid size-28 shrink-0 place-items-center rounded-3xl bg-brand-700 text-white [&>svg]:size-16">
            <DeptIcon id={token.department} />
          </span>
          <div className="text-center sm:text-left">
            <p lang={lang} className="text-4xl font-bold leading-snug sm:text-5xl">
              {names[lang]}
            </p>
            {lang !== "en" && <p className="text-lg text-muted">{dept.name}</p>}
            <p lang={lang} className="mt-1 text-4xl font-black text-brand-700 sm:text-5xl">
              {roomLabel(token.room, lang)}
              {lang !== "en" && <span className="ml-3 text-xl font-semibold text-muted">{token.room}</span>}
            </p>
          </div>
        </div>
      </section>
      <div className="text-center">
        <p lang={lang} className="text-2xl font-semibold">
          {called ? `${roomLabel(token.room, lang)}` : S.sitAndWait[lang]}
        </p>
        {lang !== "en" && !called && <p className="text-base text-muted">{S.sitAndWait.en}</p>}
        {session.triage?.needs_review && (
          <p lang={lang} className="mx-auto mt-3 flex max-w-xl items-start gap-2 rounded-2xl bg-warn-50 px-4 py-3 text-left text-lg text-warn-700">
            <ShieldIcon className="mt-1 size-6 shrink-0" />
            <span>
              {S.needsReview[lang]}
              {lang !== "en" && <span className="block text-base">{S.needsReview.en}</span>}
            </span>
          </p>
        )}
      </div>
      {children}
    </div>
  );
}

// ---------------------------------------------------------------------------- teach-back

function TimeTile({ on, icon, label, lang }: { on: boolean; icon: ReactNode; label: L3; lang: Language }) {
  return (
    <div
      className={`relative flex flex-1 flex-col items-center gap-1 rounded-2xl border-4 px-2 py-3 ${
        on ? "border-amber-600 bg-amber-100 text-amber-950 shadow-sm" : "border-dashed border-slate-300 bg-slate-50 text-slate-500"
      }`}
    >
      <span className={`[&>svg]:size-14 ${on ? "" : "opacity-40"}`}>{icon}</span>
      <span lang={lang} className="text-xl font-bold">
        {label[lang]}
      </span>
      {on ? (
        <span className="absolute -right-2 -top-2 grid size-8 place-items-center rounded-full bg-emerald-700 text-white">
          <CheckIcon className="size-5" strokeWidth={3.5} />
        </span>
      ) : (
        <span className="absolute -right-2 -top-2 grid size-8 place-items-center rounded-full bg-slate-400 text-white">
          <CrossIcon className="size-5" strokeWidth={3.5} />
        </span>
      )}
      <span className="sr-only">{on ? "yes" : "no"}</span>
    </div>
  );
}

export function PlanCard({ item, lang }: { item: PlanItem; lang: Language }) {
  const food = item.food === "before" ? S.before : item.food === "after" ? S.after : S.anyFood;
  return (
    <article className="kiosk-rise w-full rounded-[2rem] border-2 border-line bg-white p-5 shadow-md sm:p-6">
      <header className="mb-3 flex flex-wrap items-center gap-3">
        <span className="grid size-12 place-items-center rounded-2xl bg-brand-100 text-brand-800">
          <PillIcon className="size-8" />
        </span>
        <h3 className="text-3xl font-bold leading-tight">{item.medicine}</h3>
        {item.dose && <span className="rounded-full bg-surface px-4 py-1 text-xl font-semibold text-muted">{item.dose}</span>}
      </header>
      <div className="flex gap-3">
        <TimeTile on={item.morning} icon={<SunriseIcon />} label={S.morning} lang={lang} />
        <TimeTile on={item.noon} icon={<SunIcon />} label={S.noon} lang={lang} />
        <TimeTile on={item.night} icon={<MoonIcon />} label={S.night} lang={lang} />
      </div>
      <div className="mt-3 flex flex-wrap items-center gap-3 text-xl font-semibold">
        <span className="inline-flex items-center gap-2 rounded-2xl border-2 border-sky-700 bg-sky-100 px-4 py-2 text-sky-950">
          <PlateIcon className="size-8" />
          <span lang={lang}>{food[lang]}</span>
        </span>
        <span className="inline-flex items-center gap-2 rounded-2xl bg-surface px-4 py-2">
          <CalendarIcon className="size-7" />
          <span lang={lang}>
            {item.days} {S.days[lang]}
          </span>
        </span>
      </div>
    </article>
  );
}

export function TeachbackScreen({
  session,
  onListen,
  onSlow,
  speaking,
}: {
  session: Session;
  onListen: () => void;
  onSlow: () => void;
  speaking: boolean;
}) {
  const lang = session.language;
  return (
    <div className="flex w-full flex-col items-center gap-5">
      <h2 className="text-center text-2xl font-bold text-brand-800">
        <Bi text={S.adviceTitle} lang={lang} />
      </h2>
      {session.plan.map((p, idx) => (
        <PlanCard key={`${p.medicine}-${idx}`} item={p} lang={lang} />
      ))}
      {session.instructions_native && (
        <p lang={lang} className="w-full rounded-2xl bg-surface px-5 py-4 text-xl leading-relaxed">
          {session.instructions_native}
        </p>
      )}
      <div className="flex flex-wrap justify-center gap-3">
        <button type="button" onClick={onListen} className="inline-flex min-h-16 items-center gap-2 rounded-full border-2 border-brand-600 bg-white px-6 py-3 text-xl font-semibold text-brand-700 hover:bg-brand-50">
          <SpeakerIcon className={`size-7 ${speaking ? "animate-pulse" : ""}`} />
          {S.listenAgain[lang]}
        </button>
        <button type="button" onClick={onSlow} className="inline-flex min-h-16 items-center gap-2 rounded-full border-2 border-brand-600 bg-white px-6 py-3 text-xl font-semibold text-brand-700 hover:bg-brand-50">
          <SnailIcon className="size-7" />
          {S.listenSlow[lang]}
        </button>
      </div>
    </div>
  );
}

export function TeachbackBanner({ session }: { session: Session }) {
  const lang = session.language;
  const tb = session.teachback;
  if (!tb) return null;
  if (tb.passed) {
    return (
      <div role="status" className="kiosk-pop flex w-full items-center justify-center gap-4 rounded-3xl bg-emerald-600 px-6 py-5 text-white">
        <CheckIcon className="size-14 shrink-0" strokeWidth={3} />
        <Bi text={S.tbPass} lang={lang} className="text-3xl font-bold" enClass="text-lg text-white/80" />
      </div>
    );
  }
  if (tb.attempts > 0) {
    return (
      <div role="status" className="kiosk-pop w-full rounded-3xl border-2 border-amber-500 bg-amber-50 px-6 py-4 text-center text-amber-900">
        <Bi text={S.tbRetry} lang={lang} className="text-2xl font-semibold" enClass="text-base text-amber-800" />
        {tb.attempts >= 2 && (
          <div className="mt-2">
            <Bi text={S.tbFlag} lang={lang} className="text-xl" enClass="text-base text-amber-800" />
          </div>
        )}
      </div>
    );
  }
  return null;
}


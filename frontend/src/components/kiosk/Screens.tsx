// Presentational screens for the kiosk stages. All state lives in pages/Kiosk/index.tsx.

import type { ReactNode } from "react";
import { DEPARTMENTS, EMERGENCY_COUNTER, type Language, type PlanItem, type Session } from "../../lib/api";
import {
  AlertIcon,
  AllergyIcon,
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
import { DEPT_NATIVE, S, roomLabel, type L3 } from "./i18n";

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
    <section className="kiosk-rise w-full rounded-3xl border-2 border-brand-100 bg-brand-50 px-6 py-7 text-center sm:px-10">
      <p lang={lang} className="text-3xl font-semibold leading-snug text-brand-800 sm:text-4xl">
        {session.prompt.text_native}
      </p>
      {lang !== "en" && <p className="mt-3 text-lg text-muted">{session.prompt.text_en}</p>}
      <button
        type="button"
        onClick={onReplay}
        className="mt-5 inline-flex items-center gap-2 rounded-full border-2 border-brand-600 bg-white px-5 py-2.5 text-lg font-semibold text-brand-700"
      >
        <SpeakerIcon className={`size-6 ${speaking ? "animate-pulse" : ""}`} />
        {S.hearAgain[lang]}
      </button>
    </section>
  );
}

const STEPS = ["consent", "name", "complaint", "followups", "readback"] as const;

export function StepDots({ stage }: { stage: string }) {
  const idx = STEPS.indexOf(stage as (typeof STEPS)[number]);
  return (
    <ol className="flex items-center justify-center gap-2" aria-label={`Step ${idx + 1} of ${STEPS.length}`}>
      {STEPS.map((s, i) => (
        <li
          key={s}
          className={`h-2.5 rounded-full transition-all ${
            i < idx ? "w-6 bg-brand-600" : i === idx ? "w-10 bg-brand-700" : "w-6 bg-slate-300"
          }`}
        />
      ))}
    </ol>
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
      className={`flex min-h-24 flex-1 items-center justify-center gap-3 rounded-3xl border-4 px-6 py-4 text-3xl font-bold shadow-md transition active:scale-95 disabled:opacity-50 ${colours}`}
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
        {rows.map((r) => (
          <li key={r.label.en} className="flex items-center gap-4 rounded-2xl bg-surface px-4 py-3">
            <span className="grid size-14 shrink-0 place-items-center rounded-2xl bg-brand-100 text-brand-800 [&>svg]:size-8">{r.icon}</span>
            <span className="min-w-0">
              <span className="block text-base text-muted" lang={lang}>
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
    <div role="alertdialog" aria-label="Emergency" className="kiosk-flash fixed inset-0 z-50 flex flex-col items-center justify-center gap-6 overflow-y-auto bg-red-700 px-6 py-8 text-center text-white">
      <AlertIcon className="size-28 shrink-0 sm:size-36" strokeWidth={1.6} />
      <h1 lang={lang} className="text-5xl font-black leading-tight sm:text-7xl">
        {S.emergencyHead[lang]}
      </h1>
      {lang !== "en" && <p className="text-3xl font-bold sm:text-4xl">{S.emergencyHead.en}</p>}
      <p className="rounded-full bg-white px-8 py-3 text-4xl font-black text-red-800 sm:text-5xl">{EMERGENCY_COUNTER}</p>
      <p lang={lang} className="max-w-2xl text-2xl font-medium">
        {S.emergencySub[lang]}
      </p>
      {lang !== "en" && <p className="-mt-3 text-lg text-white/80">{S.emergencySub.en}</p>}
      {flags.length > 0 && (
        <ul className="flex flex-wrap justify-center gap-2">
          {flags.map((f) => (
            <li key={f.code} lang={lang} className="rounded-full bg-white/20 px-4 py-1.5 text-xl font-semibold">
              {lang === "en" ? f.label_en : f.label_native}
            </li>
          ))}
        </ul>
      )}
      <div className="mt-2 flex flex-wrap justify-center gap-3">
        {alarmOn && (
          <button type="button" onClick={onMute} className="inline-flex items-center gap-2 rounded-2xl border-2 border-white px-6 py-3 text-xl font-semibold">
            <SpeakerOffIcon className="size-6" />
            {S.muteAlarm.en}
          </button>
        )}
        <button type="button" onClick={onRestart} className="rounded-2xl border-2 border-white/60 px-6 py-3 text-xl font-semibold text-white/90">
          {S.newPatient.en}
        </button>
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
        <div className={`px-4 py-3 text-xl font-semibold ${called ? "bg-emerald-700 text-white" : "bg-brand-700 text-white"}`}>
          {called ? (
            <>
              <span lang={lang}>{S.yourTurn[lang]}</span>
              {lang !== "en" && <span className="ml-2 text-base font-normal opacity-90">· {S.yourTurn.en}</span>}
            </>
          ) : (
            <>
              <span lang={lang}>{S.yourToken[lang]}</span>
              {lang !== "en" && <span className="ml-2 text-base font-normal opacity-90">· {S.yourToken.en}</span>}
            </>
          )}
        </div>
        <p className="py-6 text-[5.5rem] font-black leading-none tracking-wider text-brand-800 sm:text-[8rem]" aria-label={`Token ${token.token}`}>
          {token.token}
        </p>
        <div className="mx-4 mb-6 flex flex-col items-center justify-center gap-4 rounded-3xl bg-surface px-5 py-5 sm:flex-row sm:gap-8">
          <span className="grid size-24 shrink-0 place-items-center rounded-3xl bg-brand-100 text-brand-800 [&>svg]:size-14">
            <DeptIcon id={token.department} />
          </span>
          <div className="text-center sm:text-left">
            <p lang={lang} className="text-4xl font-bold leading-snug">
              {names[lang]}
            </p>
            {lang !== "en" && <p className="text-lg text-muted">{dept.name}</p>}
            <p lang={lang} className="mt-1 text-4xl font-black text-brand-700">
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
      className={`relative flex flex-1 flex-col items-center gap-1 rounded-2xl border-2 px-2 py-3 ${
        on ? "border-amber-500 bg-amber-100 text-amber-900" : "border-slate-200 bg-slate-50 text-slate-300"
      }`}
    >
      <span className="[&>svg]:size-12">{icon}</span>
      <span lang={lang} className="text-lg font-semibold">
        {label[lang]}
      </span>
      {!on && <span className="absolute inset-x-3 top-1/2 h-0.5 -rotate-12 bg-slate-300" aria-hidden="true" />}
      <span className="sr-only">{on ? "yes" : "no"}</span>
    </div>
  );
}

export function PlanCard({ item, lang }: { item: PlanItem; lang: Language }) {
  const food = item.food === "before" ? S.before : item.food === "after" ? S.after : S.anyFood;
  return (
    <article className="kiosk-rise w-full rounded-3xl border-2 border-line bg-white p-5 shadow-sm">
      <header className="mb-3 flex flex-wrap items-center gap-3">
        <span className="grid size-12 place-items-center rounded-2xl bg-brand-100 text-brand-800">
          <PillIcon className="size-8" />
        </span>
        <h3 className="text-3xl font-bold leading-tight">{item.medicine}</h3>
        {item.dose && <span className="rounded-full bg-surface px-4 py-1 text-xl font-semibold text-muted">{item.dose}</span>}
      </header>
      <div className="flex gap-2">
        <TimeTile on={item.morning} icon={<SunriseIcon />} label={S.morning} lang={lang} />
        <TimeTile on={item.noon} icon={<SunIcon />} label={S.noon} lang={lang} />
        <TimeTile on={item.night} icon={<MoonIcon />} label={S.night} lang={lang} />
      </div>
      <div className="mt-3 flex flex-wrap items-center gap-3 text-xl font-semibold">
        <span className="inline-flex items-center gap-2 rounded-2xl bg-sky-100 px-4 py-2 text-sky-900">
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
        <button type="button" onClick={onListen} className="inline-flex items-center gap-2 rounded-full border-2 border-brand-600 bg-white px-5 py-3 text-xl font-semibold text-brand-700">
          <SpeakerIcon className={`size-7 ${speaking ? "animate-pulse" : ""}`} />
          {S.listenAgain[lang]}
        </button>
        <button type="button" onClick={onSlow} className="inline-flex items-center gap-2 rounded-full border-2 border-brand-600 bg-white px-5 py-3 text-xl font-semibold text-brand-700">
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


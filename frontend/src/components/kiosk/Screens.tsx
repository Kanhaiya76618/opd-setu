// Presentational screens for the kiosk stages. All state lives in pages/Kiosk/index.tsx.

import { useEffect, useState, type ReactNode } from "react";
import { AnimatePresence, motion, useReducedMotion } from "motion/react";
import { createPortal } from "react-dom";
import { Link } from "react-router-dom";
import { doctorTitle, usePatientToken } from "../../lib/auth";
import { DEPARTMENTS, type Language, type PlanItem, type Session } from "../../lib/api";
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
import { BOUNCE_SPRING, EASE_OUT, PRESS_SPRING, SOFT_SPRING, itemVariants, listVariants } from "./motion";
import { DEPT_NATIVE, STAGE_LABELS, S, counterHead, roomLabel, type L3 } from "./i18n";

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

/** Checkmark that draws itself (SVG pathLength). Shown fully drawn under reduced motion. */
export function DrawCheck({ className = "size-10", delay = 0, strokeWidth = 3.2 }: { className?: string; delay?: number; strokeWidth?: number }) {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={strokeWidth} strokeLinecap="round" strokeLinejoin="round" className={className} aria-hidden="true">
      <motion.path
        d="M5 12.5l4.5 4.5L19 7"
        initial={{ pathLength: 0, opacity: 0 }}
        animate={{ pathLength: 1, opacity: 1 }}
        transition={{ duration: 0.6, delay, ease: EASE_OUT }}
      />
    </svg>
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
    <section className="w-full rounded-[2rem] border-2 border-brand-100 bg-brand-50 px-6 py-8 text-center shadow-sm sm:px-10">
      <AnimatePresence mode="wait" initial={false}>
        <motion.div
          key={session.prompt.text_native}
          initial={{ opacity: 0, y: 10 }}
          animate={{ opacity: 1, y: 0, transition: { duration: 0.35, ease: EASE_OUT } }}
          exit={{ opacity: 0, transition: { duration: 0.15 } }}
        >
          <p lang={lang} className="text-3xl font-semibold leading-snug text-brand-800 sm:text-4xl">
            {session.prompt.text_native}
          </p>
          {lang !== "en" && <p className="mt-3 text-lg leading-relaxed text-muted">{session.prompt.text_en}</p>}
        </motion.div>
      </AnimatePresence>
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
                <span aria-hidden="true" className="absolute right-1/2 top-5 h-1.5 w-full -translate-y-1/2 overflow-hidden rounded-full bg-slate-300">
                  <motion.span
                    className="absolute inset-0 origin-left rounded-full bg-brand-700"
                    initial={false}
                    animate={{ scaleX: i <= current ? 1 : 0 }}
                    transition={{ duration: 0.6, ease: EASE_OUT }}
                  />
                </span>
              )}
              <span
                className={`relative z-10 grid size-11 place-items-center rounded-full border-4 text-lg font-black transition-colors duration-300 ${
                  done ? "border-brand-700 bg-brand-700 text-white" : now ? "border-brand-700 bg-white text-brand-800" : "border-slate-400 bg-white text-slate-700"
                }`}
              >
                {now && (
                  <motion.span
                    layoutId="stage-active-ring"
                    aria-hidden="true"
                    className="absolute -inset-2 rounded-full border-4 border-brand-600/40 bg-brand-100/60"
                    style={{ zIndex: -1 }}
                    transition={{ type: "spring", stiffness: 160, damping: 22 }}
                  />
                )}
                {done ? <CheckIcon className="size-6" strokeWidth={3} /> : i + 1}
              </span>
              <span lang={lang} className={`text-lg leading-snug ${now ? "font-bold text-brand-800" : "font-medium text-slate-700"}`}>
                {l[lang]}
              </span>
              {lang !== "en" && <span className="-mt-1 text-sm text-slate-700">{l.en}</span>}
              {now && i === 0 && sub >= 0 && (
                <span className="mt-1 flex gap-1.5" aria-label={`Step ${sub + 1} of ${SPEAK_STEPS.length}`}>
                  {SPEAK_STEPS.map((x, k) => (
                    <motion.span
                      key={x}
                      className={`h-2 rounded-full ${k <= sub ? "bg-brand-700" : "bg-slate-300"}`}
                      initial={false}
                      animate={{ width: k <= sub ? 20 : 10 }}
                      transition={{ duration: 0.4, ease: EASE_OUT }}
                    />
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
    <motion.button
      type="button"
      onClick={onClick}
      disabled={disabled}
      whileTap={disabled ? undefined : { scale: 0.97 }}
      transition={PRESS_SPRING}
      className={`flex min-h-20 flex-1 items-center justify-center gap-3 rounded-3xl border-4 px-6 py-4 text-3xl font-bold shadow-md transition-colors disabled:opacity-50 ${colours}`}
    >
      {icon}
      <span className="text-left leading-snug">{children}</span>
    </motion.button>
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
        <Bi text={no} lang={lang} enClass="text-lg font-medium text-red-800" />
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

/** Value that, when it changes (a correction), shows the old one struck through and the new one highlighted. */
function RowValue({ value, lang }: { value: string; lang: Language }) {
  const [state, setState] = useState<{ cur: string; old: string | null }>({ cur: value, old: null });
  if (state.cur !== value) setState({ cur: value, old: state.cur });
  useEffect(() => {
    if (state.old === null) return;
    const t = window.setTimeout(() => setState((x) => ({ ...x, old: null })), 4000);
    return () => window.clearTimeout(t);
  }, [state.old]);
  return (
    <span className="block" lang={lang}>
      <AnimatePresence initial={false}>
        {state.old !== null && (
          <motion.span
            key="old"
            className="block break-words text-lg leading-snug text-slate-700 line-through decoration-red-700 decoration-2"
            initial={{ opacity: 0, height: 0 }}
            animate={{ opacity: 1, height: "auto" }}
            exit={{ opacity: 0, height: 0 }}
            transition={{ duration: 0.4 }}
          >
            {state.old}
          </motion.span>
        )}
      </AnimatePresence>
      <motion.span
        key={state.cur}
        className="-mx-1 block break-words rounded-lg px-1 text-2xl font-semibold leading-snug"
        initial={state.old !== null ? { backgroundColor: "rgba(252,211,77,0.85)" } : false}
        animate={{ backgroundColor: "rgba(252,211,77,0)" }}
        transition={{ duration: 2.2, ease: "easeOut" }}
      >
        {state.cur}
      </motion.span>
    </span>
  );
}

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
    <section className="w-full rounded-3xl border-2 border-line bg-white p-5 shadow-sm sm:p-7" aria-label={S.readbackTitle.en}>
      <h2 className="mb-4 text-center text-xl font-semibold leading-snug text-muted">
        <span lang={lang}>{S.readbackTitle[lang]}</span>
        {lang !== "en" && <span className="ml-2 text-base font-normal">· {S.readbackTitle.en}</span>}
      </h2>
      <motion.ul className="grid gap-3 sm:grid-cols-2" variants={listVariants} initial="hidden" animate="show">
        {rows.map((r) => (
          <motion.li key={r.label.en} variants={itemVariants} className="flex items-center gap-4 rounded-2xl border border-line bg-surface px-4 py-3">
            <span className="grid size-14 shrink-0 place-items-center rounded-2xl bg-brand-100 text-brand-800 [&>svg]:size-8">{r.icon}</span>
            <span className="min-w-0">
              <span className="block text-lg font-medium leading-snug text-muted" lang={lang}>
                {r.label[lang]}
              </span>
              <RowValue value={r.value} lang={lang} />
            </span>
          </motion.li>
        ))}
      </motion.ul>
    </section>
  );
}

// ---------------------------------------------------------------------------- emergency

export function EmergencyScreen({
  session,
  alarmOn,
  onMute,
  onRestart,
  pollOk = true,
}: {
  session: Session;
  alarmOn: boolean;
  onMute: () => void;
  onRestart: () => void;
  /** False while the live check of the session is failing (network); shown, never a blank screen. */
  pollOk?: boolean;
}) {
  const lang = session.language;
  const counter = session.emergency_counter ?? null;
  const waitPos = session.emergency_wait_position ?? null;
  const head: L3 = counter != null ? counterHead(counter) : waitPos != null ? S.emergencyStay : S.emergencyAssigning;
  const flags = session.triage?.red_flags ?? [];
  const reduce = !!useReducedMotion();
  const loggedIn = !!usePatientToken();
  const it = session.intake;
  const told: [string, string][] = [];
  if (it.name) told.push(["Name", it.name]);
  if (it.complaint_text) told.push(["Complaint", it.complaint_text]);
  else if (it.symptoms.length) told.push(["Complaint", it.symptoms.join(", ")]);
  if (it.duration_days != null) told.push(["Since", `${it.duration_days} ${it.duration_days === 1 ? "day" : "days"}`]);
  // Portal to <body>: the kiosk's stage transitions use CSS transforms, and a transformed
  // ancestor turns `position: fixed` into "fixed to that ancestor", so the red overlay only
  // covered part of the window. Rendering at the body keeps it truly full-screen.
  return createPortal(
    <motion.div
      role="alertdialog"
      aria-modal="true"
      aria-label="Emergency"
      className="fixed inset-0 z-[100] flex h-dvh w-screen flex-col items-center overflow-y-auto overscroll-contain bg-red-800 px-5 py-8 text-center text-white sm:py-12"
      // slow breathing between two dark reds (both keep white text above 7:1)
      animate={reduce ? undefined : { backgroundColor: ["#991b1b", "#b91c1c", "#991b1b"] }}
      transition={{ duration: 5, repeat: Infinity, ease: "easeInOut" }}
    >
      <div className="my-auto flex w-full max-w-3xl flex-col items-center gap-5">
        <motion.span
          className="grid size-32 shrink-0 place-items-center rounded-full bg-white text-red-800 shadow-2xl sm:size-40"
          initial={{ scale: 0.8, opacity: 0 }}
          animate={{ scale: 1, opacity: 1 }}
          transition={SOFT_SPRING}
        >
          <AlertIcon className="size-20 sm:size-24" strokeWidth={1.8} />
        </motion.span>
        <h1 lang={lang} data-testid="emergency-head" className={`max-w-full font-black leading-snug ${counter != null ? "text-4xl sm:text-7xl" : "text-3xl sm:text-5xl"}`}>
          {head[lang]}
        </h1>
        {lang !== "en" && <p className="text-3xl font-bold sm:text-4xl">{head.en}</p>}
        {session.emergency_ref && (
          <div className="flex w-full flex-col items-center gap-1 rounded-[2rem] border-4 border-white bg-red-950/50 px-6 py-5">
            <p lang={lang} className="text-xl font-semibold sm:text-2xl">
              {S.emergencyRef[lang]}{lang !== "en" ? ` · ${S.emergencyRef.en}` : ""}
            </p>
            {/* One line, never broken mid-number: fluid size fits "EM-20261130-001" from 320px phones to TVs. */}
            <p data-testid="emergency-ref" className="max-w-full whitespace-nowrap font-sans text-[clamp(1.5rem,6.6vw,4.25rem)] font-black leading-tight tracking-normal tnum">
              {session.emergency_ref}
            </p>
          </div>
        )}
        {counter != null ? (
          <div className="flex w-full flex-col items-center gap-2 rounded-[2rem] bg-white px-6 py-6 text-red-900 shadow-2xl">
            <motion.span
              aria-hidden="true"
              className="inline-grid"
              animate={reduce ? undefined : { y: [0, 10, 0] }}
              transition={{ duration: 2.4, repeat: Infinity, ease: "easeInOut" }}
            >
              <ArrowRightIcon className="size-12 rotate-90" strokeWidth={2.4} />
            </motion.span>
            <p data-testid="emergency-counter" className="text-5xl font-black leading-tight sm:text-8xl">Counter {counter}</p>
          </div>
        ) : (
          <div role="status" className="flex w-full flex-col items-center gap-2 rounded-[2rem] bg-white px-6 py-6 text-red-900 shadow-2xl">
            <p data-testid="emergency-stay" className="text-3xl font-black leading-tight sm:text-5xl">
              {waitPos != null ? "Stay where you are" : "Please wait here"}
            </p>
            {waitPos != null && (
              <p className="text-xl font-semibold">All emergency counters are busy. You are number {waitPos} in line.</p>
            )}
          </div>
        )}
        {counter != null && (
          <p lang={lang} className="max-w-2xl text-2xl font-semibold leading-snug sm:text-3xl">
            {S.emergencySub[lang]}
          </p>
        )}
        {counter != null && lang !== "en" && <p className="-mt-3 text-xl text-white/90">{S.emergencySub.en}</p>}
        {counter != null && (
          <>
            <p lang={lang} className="max-w-2xl text-xl font-semibold leading-snug sm:text-2xl">
              {S.emergencyShow[lang].replace(/1/g, String(counter)).replace(/१/g, String(counter))}
            </p>
            {lang !== "en" && <p className="-mt-3 text-lg text-white/90">{S.emergencyShow.en.replace("Counter 1", `Counter ${counter}`)}</p>}
          </>
        )}
        <p lang={lang} className="max-w-2xl rounded-2xl bg-white/15 px-5 py-3 text-xl font-semibold leading-snug sm:text-2xl">
          {S.emergencyNoRepeat[lang]}
          {lang !== "en" && <span className="mt-1 block text-lg font-normal text-white/90">{S.emergencyNoRepeat.en}</span>}
        </p>
        <p data-testid="emergency-live" role="status" className="inline-flex items-center gap-2 rounded-full bg-black/25 px-4 py-1.5 text-base font-semibold">
          <span aria-hidden="true" className={`size-3 rounded-full ${pollOk ? "bg-emerald-300" : "bg-amber-300"} ${reduce || !pollOk ? "" : "animate-pulse"}`} />
          {pollOk ? S.emergencyLive.en : "Reconnecting… please stay here"}
        </p>
        {told.length > 0 && (
          <div className="w-full max-w-2xl rounded-2xl border-2 border-white/60 bg-white/10 px-5 py-3 text-left">
            <p className="text-base font-bold uppercase tracking-wide text-white/90">{S.youToldUs.en}</p>
            <ul className="mt-1 space-y-0.5 text-xl">
              {told.map(([k, v]) => (
                <li key={k}>
                  <span className="font-semibold">{k}:</span> <span lang={lang}>{v}</span>
                </li>
              ))}
            </ul>
          </div>
        )}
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
          {loggedIn && (
            <Link to="/my-visits" className="inline-flex min-h-16 items-center rounded-2xl border-2 border-white bg-white px-6 py-3 text-xl font-semibold text-red-900 no-underline">
              {S.myVisits.en}
            </Link>
          )}
          <button type="button" onClick={onRestart} className="min-h-16 rounded-2xl border-2 border-white/70 px-6 py-3 text-xl font-semibold text-white">
            {S.newPatient.en}
          </button>
        </div>
      </div>
    </motion.div>,
    document.body,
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
  const reduce = !!useReducedMotion();
  return (
    <div className="flex w-full flex-col items-center gap-6">
      <div className="relative w-full">
      {/* gentle celebratory pulse: a soft halo that expands and fades, twice (no confetti) */}
      {!reduce && (
        <motion.span
          key={called ? "called" : "issued"}
          aria-hidden="true"
          className="pointer-events-none absolute inset-0 rounded-[2rem]"
          initial={{ boxShadow: `0 0 0 0 ${called ? "rgba(4,120,87,0.38)" : "rgba(11,93,75,0.38)"}` }}
          animate={{ boxShadow: `0 0 0 14px ${called ? "rgba(4,120,87,0)" : "rgba(11,93,75,0)"}` }}
          transition={{ duration: 1.8, delay: 0.7, repeat: 1, ease: "easeOut" }}
        />
      )}
      <motion.section
        initial={{ opacity: 0, scale: 0.94 }}
        animate={{ opacity: 1, scale: 1 }}
        transition={SOFT_SPRING}
        className={`w-full overflow-hidden rounded-[2rem] border-4 text-center shadow-lg ${
          called ? "border-emerald-700 bg-emerald-50" : "border-brand-700 bg-white"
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
        <motion.p
          className="py-6 text-[clamp(4.5rem,2.5rem+11vw,10rem)] font-sans font-black leading-none tracking-wider text-brand-800 tnum sm:text-[10rem]"
          aria-label={`Token ${token.token}`}
          initial={{ opacity: 0, scale: 0.5 }}
          animate={{ opacity: 1, scale: 1 }}
          transition={{ ...BOUNCE_SPRING, delay: 0.25 }}
        >
          {token.token}
        </motion.p>
        <div className="mx-4 mb-6 flex flex-col items-center justify-center gap-4 rounded-3xl bg-surface px-5 py-5 sm:flex-row sm:gap-8">
          <motion.span
            className="grid size-28 shrink-0 place-items-center rounded-3xl bg-brand-700 text-white [&>svg]:size-16"
            initial={{ opacity: 0, scale: 0.4, rotate: -10 }}
            animate={{ opacity: 1, scale: 1, rotate: 0 }}
            transition={{ ...BOUNCE_SPRING, delay: 0.55 }}
          >
            <DeptIcon id={token.department} />
          </motion.span>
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
      </motion.section>
      </div>
      <div className="text-center">
        <p lang={lang} className="text-2xl font-semibold leading-snug">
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
          <DrawCheck className="size-5" strokeWidth={3.5} delay={0.3} />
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

export function PlanCard({ item, lang, index = 0 }: { item: PlanItem; lang: Language; index?: number }) {
  const food = item.food === "before" ? S.before : item.food === "after" ? S.after : S.anyFood;
  return (
    <motion.article
      layout="position"
      initial={{ opacity: 0, y: 16 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.45, ease: EASE_OUT, delay: index * 0.1, layout: { duration: 0.4, ease: EASE_OUT } }}
      className="w-full rounded-[2rem] border-2 border-line bg-white p-5 shadow-md sm:p-6"
    >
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
    </motion.article>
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
  const tb = session.teachback;
  const needSlow = !!tb && !tb.passed && tb.attempts > 0; // a failed try: point gently at the slow button
  return (
    <div className="flex w-full flex-col items-center gap-5">
      <h2 className="text-center text-2xl font-bold leading-snug text-brand-800">
        <Bi text={S.adviceTitle} lang={lang} />
      </h2>
      {session.plan.map((p, idx) => (
        <PlanCard key={`${p.medicine}-${idx}`} item={p} lang={lang} index={idx} />
      ))}
      {session.instructions_native && (
        <motion.p layout="position" lang={lang} className="w-full rounded-2xl bg-surface px-5 py-4 text-xl leading-relaxed">
          {session.instructions_native}
        </motion.p>
      )}
      <p data-testid="prescribed-by" className="w-full rounded-2xl border-2 border-brand-600 bg-brand-50 px-5 py-3 text-center text-lg font-semibold text-brand-900">
        {session.approved_by ? `Prescribed by ${doctorTitle(session.approved_by.name)}${session.triage ? ` (${DEPARTMENTS[session.triage.department].name.replace(/ \(.*\)/, "")})` : ""}. ` : "Prescribed by your hospital doctor. "}
        OPD Setu's AI helps with intake only; your doctor decides your treatment.
      </p>
      <div className="flex flex-wrap justify-center gap-3">
        <button type="button" onClick={onListen} className="inline-flex min-h-16 items-center gap-2 rounded-full border-2 border-brand-600 bg-white px-6 py-3 text-xl font-semibold text-brand-700 hover:bg-brand-50">
          <SpeakerIcon className={`size-7 ${speaking ? "animate-pulse" : ""}`} />
          {S.listenAgain[lang]}
        </button>
        <motion.button
          type="button"
          onClick={onSlow}
          whileTap={{ scale: 0.97 }}
          animate={needSlow ? { scale: [1, 1.04, 1] } : { scale: 1 }}
          transition={needSlow ? { duration: 2.6, repeat: 3, ease: "easeInOut" } : PRESS_SPRING}
          className={`inline-flex min-h-16 items-center gap-2 rounded-full border-2 bg-white px-6 py-3 text-xl font-semibold text-brand-700 hover:bg-brand-50 ${needSlow ? "border-amber-600 ring-4 ring-amber-200" : "border-brand-600"}`}
        >
          <SnailIcon className="size-7" />
          {S.listenSlow[lang]}
        </motion.button>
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
      <motion.div
        role="status"
        initial={{ opacity: 0, scale: 0.94 }}
        animate={{ opacity: 1, scale: 1 }}
        transition={SOFT_SPRING}
        className="flex w-full items-center justify-center gap-4 rounded-3xl bg-emerald-700 px-6 py-5 text-white"
      >
        <DrawCheck className="size-14 shrink-0" strokeWidth={3} delay={0.2} />
        <Bi text={S.tbPass} lang={lang} className="text-3xl font-bold" enClass="text-lg text-white/90" />
      </motion.div>
    );
  }
  if (tb.attempts > 0) {
    return (
      <motion.div
        key={tb.attempts}
        role="status"
        initial={{ opacity: 0, x: 0 }}
        animate={{ opacity: 1, x: [0, -8, 8, -6, 6, 0] }}
        transition={{ duration: 0.9, ease: "easeInOut" }}
        className="w-full rounded-3xl border-2 border-amber-600 bg-amber-50 px-6 py-4 text-center text-amber-900"
      >
        <Bi text={S.tbRetry} lang={lang} className="text-2xl font-semibold" enClass="text-base text-amber-800" />
        {tb.attempts >= 2 && (
          <div className="mt-2">
            <Bi text={S.tbFlag} lang={lang} className="text-xl" enClass="text-base text-amber-800" />
          </div>
        )}
      </motion.div>
    );
  }
  return null;
}


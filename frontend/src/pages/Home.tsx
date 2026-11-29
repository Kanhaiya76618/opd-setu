import type { ComponentType, ReactNode, SVGProps } from "react";
import { Link } from "react-router-dom";
import { BoardIcon, DeskIcon, MicIcon, StethoscopeIcon } from "../components/Icons";
import { ArrowRightIcon, RulesIcon, ShieldIcon, SparkIcon } from "../components/staff/icons";
import StatusBanner from "../components/StatusBanner";
import { SAFETY_COPY } from "../lib/api";

interface Role {
  to: string;
  title: string;
  who: string;
  native?: ReactNode;
  description: string;
  Icon: ComponentType<SVGProps<SVGSVGElement>>;
}

const ROLES: Role[] = [
  {
    to: "/kiosk",
    title: "Patient kiosk",
    who: "Patient",
    native: (
      <>
        <span lang="ta">நோயாளர் பதிவு</span> · <span lang="hi">मरीज़ पंजीकरण</span>
      </>
    ),
    description: "Speak in Tamil, Hindi or English. Get a token for the right OPD, with a red-flag stop for emergencies.",
    Icon: MicIcon,
  },
  {
    to: "/doctor",
    title: "Doctor console",
    who: "Doctor",
    description: "One-screen English summary with the patient's own recordings, live interpretation and prescription teach-back.",
    Icon: StethoscopeIcon,
  },
  {
    to: "/desk",
    title: "Hospital desk",
    who: "Staff",
    description: "Red-flag alerts, cases needing review, grievances with reference numbers and the live agent trace.",
    Icon: DeskIcon,
  },
  {
    to: "/board",
    title: "Waiting-hall board",
    who: "Waiting hall",
    native: (
      <>
        <span lang="ta">காத்திருப்பு அறை</span> · <span lang="hi">प्रतीक्षा कक्ष</span>
      </>
    ),
    description: "Token calls shown and announced in Tamil, Hindi and English.",
    Icon: BoardIcon,
  },
];

const STEPS: [string, string][] = [
  ["Speak", "Patient describes the problem in Tamil, Hindi or English."],
  ["Confirm", "Read back and confirmed. Red flags go straight to Counter 1."],
  ["Route", "Right department, token and room, announced in the hall."],
  ["Consult", "Doctor sees an English summary with the patient's own recordings."],
  ["Understand", "Instructions in the patient's language, checked by teach-back."],
];

const LAYERS: { Icon: ComponentType<SVGProps<SVGSVGElement>>; head: string; text: string; cls: string }[] = [
  { Icon: SparkIcon, head: "Agents listen and propose", text: "Extract, phrase, translate. Every LLM call has a 4 s timeout and a rules fallback.", cls: "bg-violet-100 text-violet-800" },
  { Icon: RulesIcon, head: "Rules decide", text: "Stages, red flags, follow-ups, routing and teach-back pass/fail are plain code.", cls: "bg-emerald-100 text-emerald-800" },
  { Icon: StethoscopeIcon, head: "The doctor approves", text: "Summary and prescription are drafts until the doctor signs off.", cls: "bg-sky-100 text-sky-800" },
];

const cta =
  "inline-flex items-center gap-2 rounded-xl px-6 py-3.5 text-lg font-bold no-underline transition-colors";

export default function Home() {
  return (
    <div className="flex min-h-dvh flex-col bg-slate-50">
      <main className="mx-auto w-full max-w-6xl flex-1 px-4 py-6 sm:px-6">
        <header className="relative overflow-hidden rounded-3xl bg-gradient-to-br from-brand-800 via-brand-700 to-brand-600 p-6 text-white shadow-card sm:p-10">
          <div aria-hidden="true" className="pointer-events-none absolute -right-24 -top-24 size-80 rounded-full bg-white/10 blur-2xl" />
          <div className="relative flex flex-wrap items-center gap-3">
            <img src="/favicon.svg" alt="" className="size-10 rounded-lg bg-white/90 p-1" />
            <span className="text-xl font-bold tracking-tight">OPD Setu</span>
            <span className="rounded-full bg-white/15 px-3 py-0.5 text-sm font-semibold">Voice-first OPDs · Tamil · Hindi · English</span>
          </div>
          <h1 className="relative mt-6 max-w-4xl text-4xl font-extrabold leading-[1.15] tracking-tight sm:text-5xl">
            Speak in your language. Reach the right doctor. Understand your medicine.
          </h1>
          <p className="relative mt-3 text-lg text-brand-100" >
            <span lang="ta">உங்கள் மொழியில் பேசுங்கள்.</span> · <span lang="hi">अपनी भाषा में बोलिए।</span>
          </p>
          <p className="relative mt-4 max-w-3xl text-lg text-white/90">
            A bridge for government hospital OPDs: routing and a red-flag stop before the consultation, an evidence-backed summary
            during it, and teach-back after it.
          </p>
          <div className="relative mt-6 flex flex-wrap items-center gap-4">
            <Link to="/kiosk?sample=paati" className={`${cta} bg-amber-400 text-slate-900 shadow-lg hover:bg-amber-300`}>
              <MicIcon className="size-6" /> Try Paati’s visit <ArrowRightIcon className="size-5" />
            </Link>
            <Link to="/desk" className={`${cta} border border-white/40 text-white hover:bg-white/10`}>
              Open the hospital desk
            </Link>
            <span className="text-sm text-brand-100">Scripted Tamil patient, age 72. No microphone needed.</span>
          </div>
        </header>

        <section aria-label="Architecture" className="mt-5 rounded-2xl border border-line bg-white p-4 shadow-card">
          <ul className="grid gap-3 md:grid-cols-3">
            {LAYERS.map(({ Icon, head, text, cls }, i) => (
              <li key={head} className="relative flex gap-3">
                <span className={`flex size-10 shrink-0 items-center justify-center rounded-lg ${cls}`}>
                  <Icon className="size-5" />
                </span>
                <span>
                  <span className="block font-bold">{head}.</span>
                  <span className="block text-sm text-muted">{text}</span>
                </span>
                {i < LAYERS.length - 1 && <ArrowRightIcon aria-hidden="true" className="absolute -right-3 top-2 hidden size-5 text-slate-300 md:block" />}
              </li>
            ))}
          </ul>
          <p className="mt-3 flex items-start gap-2 border-t border-slate-100 pt-3 text-sm text-muted">
            <ShieldIcon className="mt-0.5 size-4 shrink-0 text-brand-700" />
            <span>{SAFETY_COPY}</span>
          </p>
        </section>

        <section aria-label="How it works" className="mt-8">
          <h2 className="mb-3 text-2xl font-bold">How it works</h2>
          <ol className="grid gap-3 sm:grid-cols-2 lg:grid-cols-5">
            {STEPS.map(([title, text], i) => (
              <li key={title} className="rounded-2xl border border-line bg-white p-4 shadow-card">
                <span className="flex size-8 items-center justify-center rounded-full bg-brand-600 text-sm font-bold text-white">{i + 1}</span>
                <p className="mt-2 text-lg font-bold">{title}</p>
                <p className="text-sm text-muted">{text}</p>
              </li>
            ))}
          </ol>
        </section>

        <nav aria-label="Choose a screen" className="mt-8">
          <h2 className="mb-3 text-2xl font-bold">Four screens, one flow</h2>
          <ul className="grid grid-cols-1 gap-4 md:grid-cols-2">
            {ROLES.map(({ to, title, who, native, description, Icon }) => (
              <li key={to}>
                <Link
                  to={to}
                  className="group flex h-full gap-4 rounded-2xl border border-line bg-white p-5 text-ink no-underline shadow-card transition-colors hover:border-brand-600 hover:bg-brand-50"
                >
                  <span className="flex size-14 shrink-0 items-center justify-center rounded-xl bg-brand-50 text-brand-700 group-hover:bg-white">
                    <Icon className="size-8" />
                  </span>
                  <span className="flex min-w-0 flex-1 flex-col gap-0.5">
                    <span className="text-xs font-bold uppercase tracking-wide text-brand-700">{who}</span>
                    <span className="flex items-center gap-2 text-xl font-bold">
                      {title}
                      <ArrowRightIcon className="size-5 text-slate-300 transition group-hover:translate-x-1 group-hover:text-brand-700" />
                    </span>
                    {native && <span className="text-base text-muted">{native}</span>}
                    <span className="text-base text-slate-700">{description}</span>
                  </span>
                </Link>
              </li>
            ))}
          </ul>
        </nav>

        <div className="mt-8">
          <StatusBanner />
        </div>
      </main>

      <footer className="border-t border-line bg-white">
        <p className="mx-auto max-w-6xl px-4 py-4 text-sm text-muted sm:px-6">
          {SAFETY_COPY} Open this page at <strong>http://localhost:8000</strong> in Chrome so the microphone works.
        </p>
      </footer>
    </div>
  );
}

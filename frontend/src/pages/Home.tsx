import type { ComponentType, ReactNode, SVGProps } from "react";
import { Link } from "react-router-dom";
import { BoardIcon, DeskIcon, MicIcon, StethoscopeIcon } from "../components/Icons";
import StatusBanner from "../components/StatusBanner";
import { SAFETY_COPY } from "../lib/api";

interface Role {
  to: string;
  title: string;
  native?: ReactNode;
  description: string;
  Icon: ComponentType<SVGProps<SVGSVGElement>>;
}

const ROLES: Role[] = [
  {
    to: "/kiosk",
    title: "Patient kiosk",
    native: (
      <>
        <span lang="ta">நோயாளர் பதிவு</span> · <span lang="hi">मरीज़ पंजीकरण</span>
      </>
    ),
    description: "Speak in Tamil, Hindi or English. Describe the problem and get a token for the right OPD.",
    Icon: MicIcon,
  },
  {
    to: "/doctor",
    title: "Doctor console",
    description: "Department queue, one-screen English summary, live interpretation and prescription teach-back.",
    Icon: StethoscopeIcon,
  },
  {
    to: "/desk",
    title: "Hospital desk",
    description: "Red-flag alerts, cases that need review, scheme eligibility and voice grievances.",
    Icon: DeskIcon,
  },
  {
    to: "/board",
    title: "Waiting-hall board",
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
  ["Understood", "Read back and confirmed. Red flags go straight to Counter 1."],
  ["Routed", "Right department, token and room, announced in the hall."],
  ["Treated", "Doctor sees an English summary with the patient's own recordings."],
  ["Understood", "Instructions in the patient's language, checked by teach-back."],
];

export default function Home() {
  return (
    <div className="flex min-h-dvh flex-col">
      <main className="mx-auto w-full max-w-6xl flex-1 px-4 py-8 sm:px-6">
        <header className="mb-8 rounded-3xl bg-gradient-to-br from-brand-50 via-white to-sky-50 p-6 ring-1 ring-brand-100 sm:p-10">
          <div className="flex flex-wrap items-center gap-5">
            <img src="/favicon.svg" alt="" className="size-16" />
            <div className="min-w-0 flex-1">
              <h1 className="text-5xl font-extrabold tracking-tight text-brand-700">OPD Setu</h1>
              <p className="mt-1 text-2xl font-medium">Speak in your language. Reach the right doctor. Understand their advice.</p>
              <p className="text-lg text-muted">
                <span lang="ta">உங்கள் மொழியில் பேசுங்கள்.</span> · <span lang="hi">अपनी भाषा में बोलिए।</span>
              </p>
            </div>
          </div>
          <p className="mt-4 max-w-3xl text-lg text-slate-700">
            A voice-first bridge between government hospital OPDs and patients who speak Tamil or Hindi: routing before the
            consultation, an evidence-backed summary during it, and teach-back after it. Agents listen and propose. Rules decide.
            The doctor approves.
          </p>
          <div className="mt-5 flex flex-wrap gap-3">
            <Link to="/kiosk?sample=paati" className="inline-flex items-center gap-2 rounded-xl bg-brand-600 px-6 py-3 text-lg font-bold text-white no-underline shadow hover:bg-brand-700">
              <MicIcon className="size-6" /> Try Paati’s visit
            </Link>
            <span className="self-center text-base text-muted">Scripted Tamil patient, age 72. No microphone needed.</span>
          </div>
        </header>

        <StatusBanner />

        <nav aria-label="Choose a screen" className="mt-8">
          <ul className="grid grid-cols-1 gap-5 md:grid-cols-2">
            {ROLES.map(({ to, title, native, description, Icon }) => (
              <li key={to}>
                <Link
                  to={to}
                  className="group flex h-full gap-4 rounded-2xl border-2 border-line bg-white p-6 text-ink no-underline shadow-sm transition hover:border-brand-600 hover:bg-brand-50"
                >
                  <Icon className="size-12 shrink-0 text-brand-700" />
                  <span className="flex flex-col gap-1">
                    <span className="text-2xl font-bold group-hover:text-brand-800">{title}</span>
                    {native && <span className="text-lg text-muted">{native}</span>}
                    <span className="text-lg">{description}</span>
                  </span>
                </Link>
              </li>
            ))}
          </ul>
        </nav>

        <section aria-label="How it works" className="mt-10">
          <h2 className="mb-3 text-2xl font-bold">How it works</h2>
          <ol className="grid gap-3 sm:grid-cols-5">
            {STEPS.map(([title, text], i) => (
              <li key={title} className="relative rounded-2xl border-2 border-line bg-white p-4">
                <span className="flex size-8 items-center justify-center rounded-full bg-brand-600 font-bold text-white">{i + 1}</span>
                <p className="mt-2 text-xl font-bold">{title}</p>
                <p className="text-base text-muted">{text}</p>
              </li>
            ))}
          </ol>
        </section>
      </main>

      <footer className="border-t-2 border-line bg-surface">
        <p className="mx-auto max-w-6xl px-4 py-4 text-base text-muted sm:px-6">
          {SAFETY_COPY} Open this page at <strong>http://localhost:8000</strong> in Chrome so the microphone works.
        </p>
      </footer>
    </div>
  );
}

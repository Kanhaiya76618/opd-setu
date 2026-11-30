import type { ComponentType, ReactNode, SVGProps } from "react";
import { motion } from "motion/react";
import { Link } from "react-router-dom";
import { BoardIcon, DeskIcon, MicIcon, StethoscopeIcon } from "../components/Icons";
import { ArrowRightIcon, RulesIcon, ShieldIcon } from "../components/staff/icons";
import { fadeUp, MotionRoot, SPRING, staggerParent } from "../components/staff/motion";
import StatusBanner from "../components/StatusBanner";
import { SAFETY_COPY } from "../lib/api";

type WorkspaceTone = "patient" | "doctor" | "desk" | "board";

interface Workspace {
  to: string;
  title: string;
  audience: string;
  native?: ReactNode;
  description: string;
  action: string;
  tone: WorkspaceTone;
  Icon: ComponentType<SVGProps<SVGSVGElement>>;
}

const WORKSPACES: Workspace[] = [
  {
    to: "/kiosk",
    title: "Patient kiosk",
    audience: "Patient services",
    native: (
      <>
        <span lang="ta">நோயாளர் பதிவு</span> · <span lang="hi">मरीज़ पंजीकरण</span>
      </>
    ),
    description: "Register in your language, explain the problem, and receive a token for the right OPD.",
    action: "Start a visit",
    tone: "patient",
    Icon: MicIcon,
  },
  {
    to: "/doctor",
    title: "Doctor console",
    audience: "Clinical team",
    description: "Review the queue, the patient’s own words, clinical summary, and teach-back before sign-off.",
    action: "Open console",
    tone: "doctor",
    Icon: StethoscopeIcon,
  },
  {
    to: "/desk",
    title: "Hospital desk",
    audience: "Front desk & nursing",
    description: "Monitor red-flag alerts, cases needing review, grievances, and decision traceability.",
    action: "Open hospital desk",
    tone: "desk",
    Icon: DeskIcon,
  },
  {
    to: "/board",
    title: "Waiting-hall board",
    audience: "Public display",
    native: (
      <>
        <span lang="ta">காத்திருப்பு அறை</span> · <span lang="hi">प्रतीक्षा कक्ष</span>
      </>
    ),
    description: "Show and announce called tokens clearly in Tamil, Hindi, and English.",
    action: "Open board",
    tone: "board",
    Icon: BoardIcon,
  },
];

const VISIT_STEPS = [
  ["1", "Tell us your language", "Tamil, Hindi, or English—by voice or by typing."],
  ["2", "Complete the safety check", "Urgent symptoms are sent to the emergency counter first."],
  ["3", "Keep your token with you", "Your department and room are shown and announced in the hall."],
] as const;

const TONE: Record<WorkspaceTone, { card: string; icon: string; eyebrow: string; title: string; copy: string; action: string }> = {
  patient: {
    card: "border-brand-700 bg-brand-700",
    icon: "bg-white/15 text-white ring-1 ring-white/25",
    eyebrow: "text-brand-100",
    title: "text-white",
    copy: "text-white/85",
    action: "bg-white text-brand-800 hover:bg-brand-50",
  },
  doctor: {
    card: "border-line bg-white",
    icon: "bg-clinical-50 text-clinical-700",
    eyebrow: "text-clinical-700",
    title: "text-ink",
    copy: "text-muted",
    action: "border border-clinical-700 text-clinical-700 hover:bg-clinical-50",
  },
  desk: {
    card: "border-line bg-white",
    icon: "bg-brand-50 text-brand-700",
    eyebrow: "text-brand-700",
    title: "text-ink",
    copy: "text-muted",
    action: "border border-brand-600 text-brand-700 hover:bg-brand-50",
  },
  board: {
    card: "border-night bg-night",
    icon: "bg-white/10 text-board-accent ring-1 ring-white/15",
    eyebrow: "text-board-accent",
    title: "text-white",
    copy: "text-slate-300",
    action: "border border-white/35 text-white hover:bg-white/10",
  },
};

export default function Home() {
  return (
    <MotionRoot>
      <div className="flex min-h-dvh flex-col bg-surface">
        <a
          href="#main"
          className="sr-only focus:not-sr-only focus:absolute focus:left-3 focus:top-3 focus:z-50 focus:rounded-lg focus:bg-white focus:px-4 focus:py-2 focus:text-brand-800 focus:shadow-card"
        >
          Skip to main content
        </a>

        <header className="border-b border-line bg-white">
          <div className="mx-auto flex max-w-[1400px] flex-wrap items-center gap-x-5 gap-y-3 px-4 py-3 sm:px-6">
            <Link to="/" className="mr-auto flex items-center gap-3 text-ink no-underline">
              <img src="/favicon.svg" alt="" className="size-9 rounded-lg bg-brand-50 p-1" />
              <span className="flex flex-col leading-tight">
                <span className="text-lg font-bold tracking-tight">OPD Setu</span>
                <span className="text-xs font-medium text-muted">Hospital OPD workspace</span>
              </span>
            </Link>
            <nav
              aria-label="Primary navigation"
              className="order-3 flex w-full items-center gap-1 border-t border-line pt-2 text-sm font-semibold sm:order-none sm:w-auto sm:border-0 sm:pt-0"
            >
              <a href="#patient-services" className="rounded-md px-3 py-2 text-muted no-underline transition-colors hover:bg-brand-50 hover:text-brand-800">
                Patient services
              </a>
              <a href="#workspaces" className="rounded-md px-3 py-2 text-muted no-underline transition-colors hover:bg-brand-50 hover:text-brand-800">
                Workspaces
              </a>
              <Link to="/my-visits" className="rounded-md px-3 py-2 text-muted no-underline transition-colors hover:bg-brand-50 hover:text-brand-800">
                My visits
              </Link>
            </nav>
          </div>
        </header>

        <main id="main" className="mx-auto w-full max-w-[1400px] flex-1 px-4 py-6 sm:px-6 sm:py-8">
          <motion.section
            id="patient-services"
            aria-labelledby="start-visit-heading"
            variants={staggerParent(0.08, 0.04)}
            initial="hidden"
            animate="show"
            className="grid overflow-hidden rounded-2xl border border-line bg-white shadow-card lg:grid-cols-[minmax(0,1.2fr)_minmax(20rem,0.8fr)]"
          >
            <div className="p-5 sm:p-7">
              <motion.div variants={fadeUp} className="flex flex-wrap items-center gap-2">
                <span className="inline-flex items-center gap-2 rounded-full bg-brand-50 px-3 py-1.5 text-sm font-semibold text-brand-800">
                  <MicIcon className="size-4" /> Patient reception
                </span>
                <span className="text-sm font-medium text-muted">Voice-first · Tamil · Hindi · English</span>
              </motion.div>
              <motion.h1 id="start-visit-heading" variants={fadeUp} className="mt-5 max-w-2xl text-3xl font-bold tracking-tight text-ink sm:text-4xl">
                Start an OPD visit with the right information, in the patient’s language.
              </motion.h1>
              <motion.p variants={fadeUp} className="mt-3 max-w-2xl text-lg text-muted">
                <span lang="ta">உங்கள் மொழியில் பேசுங்கள்.</span> · <span lang="hi">अपनी भाषा में बोलिए।</span> · A guided check-in routes each visit before the consultation.
              </motion.p>
              <motion.div variants={fadeUp} className="mt-6 flex flex-wrap items-center gap-3">
                <motion.div whileHover={{ y: -1 }} whileTap={{ scale: 0.98 }} transition={SPRING}>
                  <Link to="/kiosk" className="inline-flex min-h-12 items-center gap-2 rounded-xl bg-brand-600 px-5 py-3 text-base font-bold text-white no-underline shadow-sm transition-colors hover:bg-brand-700">
                    Begin at the kiosk <ArrowRightIcon className="size-5" />
                  </Link>
                </motion.div>
                <Link to="/my-visits" className="inline-flex min-h-12 items-center rounded-xl border border-line bg-white px-5 py-3 text-base font-semibold text-ink no-underline transition-colors hover:bg-slate-50">
                  View my visits
                </Link>
              </motion.div>
              <motion.p variants={fadeUp} className="mt-4 text-sm text-muted">
                Testing the flow? <Link to="/kiosk?sample=paati" className="font-semibold text-clinical-700 underline underline-offset-2">Run a guided sample visit</Link> without using a microphone.
              </motion.p>
            </div>

            <motion.aside variants={fadeUp} aria-label="Before the visit" className="border-t border-line bg-slate-50 p-5 sm:p-7 lg:border-l lg:border-t-0">
              <p className="text-sm font-bold uppercase tracking-[0.08em] text-brand-700">At the visit</p>
              <ol className="mt-4 space-y-4">
                {VISIT_STEPS.map(([number, title, detail]) => (
                  <li key={number} className="flex gap-3">
                    <span className="flex size-8 shrink-0 items-center justify-center rounded-full bg-brand-600 text-sm font-bold text-white tnum">{number}</span>
                    <span>
                      <span className="block font-semibold text-ink">{title}</span>
                      <span className="mt-0.5 block text-sm leading-6 text-muted">{detail}</span>
                    </span>
                  </li>
                ))}
              </ol>
              <div className="mt-5 flex items-start gap-2 rounded-xl border border-danger-700/20 bg-danger-50 px-3 py-3 text-sm leading-6 text-slate-800">
                <ShieldIcon className="mt-0.5 size-5 shrink-0 text-danger-700" />
                <p><strong>Emergency symptoms?</strong> Tell the nearest hospital staff member immediately. The kiosk will also stop and direct urgent cases.</p>
              </div>
            </motion.aside>
          </motion.section>

          <section id="workspaces" aria-labelledby="workspaces-heading" className="mt-8 scroll-mt-6">
            <div className="flex flex-wrap items-end justify-between gap-3">
              <div>
                <p className="text-sm font-bold uppercase tracking-[0.08em] text-brand-700">OPD workspaces</p>
                <h2 id="workspaces-heading" className="mt-1 text-2xl font-bold tracking-tight text-ink">Open the screen for your role</h2>
              </div>
              <p className="max-w-xl text-sm leading-6 text-muted">Each workspace keeps patient care, escalation, and communication in one clear operational flow.</p>
            </div>
            <motion.div
              variants={staggerParent(0.06, 0.08)}
              initial="hidden"
              whileInView="show"
              viewport={{ once: true, amount: 0.2 }}
              className="mt-4 grid gap-4 sm:grid-cols-2 xl:grid-cols-4"
            >
              {WORKSPACES.map(({ to, title, audience, native, description, action, tone, Icon }) => {
                const style = TONE[tone];
                return (
                  <motion.article key={to} variants={fadeUp} whileHover={{ y: -2 }} whileTap={{ scale: 0.99 }} transition={SPRING} className={`flex min-h-full flex-col rounded-2xl border p-5 shadow-card ${style.card}`}>
                    <div className="flex items-start justify-between gap-3">
                      <span className={`flex size-11 items-center justify-center rounded-xl ${style.icon}`}><Icon className="size-6" /></span>
                      <span className={`text-xs font-bold uppercase tracking-[0.08em] ${style.eyebrow}`}>{audience}</span>
                    </div>
                    <h3 className={`mt-5 text-xl font-bold tracking-tight ${style.title}`}>{title}</h3>
                    {native && <p className={`mt-1 text-sm ${style.copy}`}>{native}</p>}
                    <p className={`mt-3 flex-1 text-sm leading-6 ${style.copy}`}>{description}</p>
                    <Link to={to} className={`mt-5 inline-flex min-h-11 items-center justify-center gap-2 rounded-lg px-3 py-2 text-sm font-bold no-underline transition-colors ${style.action}`}>
                      {action} <ArrowRightIcon className="size-4" />
                    </Link>
                  </motion.article>
                );
              })}
            </motion.div>
          </section>

          <section aria-label="Safety and service status" className="mt-8 grid gap-4 xl:grid-cols-[minmax(0,0.9fr)_minmax(0,1.1fr)]">
            <article className="rounded-2xl border border-line bg-white p-5 shadow-card sm:p-6">
              <div className="flex items-start gap-3">
                <span className="flex size-10 shrink-0 items-center justify-center rounded-xl bg-brand-50 text-brand-700"><RulesIcon className="size-5" /></span>
                <div>
                  <p className="text-sm font-bold uppercase tracking-[0.08em] text-brand-700">Clinical safeguards</p>
                  <h2 className="mt-1 text-xl font-bold tracking-tight">The right people stay in control.</h2>
                  <p className="mt-2 max-w-2xl text-sm leading-6 text-muted">Rules handle red flags, routing, follow-ups, and teach-back checks. Summaries and prescriptions remain drafts until a doctor approves them.</p>
                </div>
              </div>
              <p className="mt-5 border-t border-line pt-4 text-sm leading-6 text-muted"><ShieldIcon className="mr-2 inline size-4 text-brand-700" />{SAFETY_COPY}</p>
            </article>
            <section aria-label="Service availability" className="rounded-2xl border border-line bg-white p-4 shadow-card sm:p-5">
              <p className="mb-3 text-sm font-bold uppercase tracking-[0.08em] text-brand-700">Service availability</p>
              <StatusBanner />
            </section>
          </section>
        </main>

        <footer className="border-t border-line bg-white">
          <p className="mx-auto max-w-[1400px] px-4 py-4 text-sm leading-6 text-muted sm:px-6">OPD Setu is a hospital workflow prototype. Use the nearest hospital counter for urgent help.</p>
        </footer>
      </div>
    </MotionRoot>
  );
}

import type { ComponentType, ReactNode, SVGProps } from "react";
import { motion } from "motion/react";
import { Link } from "react-router-dom";
import { BoardIcon, DeskIcon, MicIcon, StethoscopeIcon } from "../components/Icons";
import { ArrowRightIcon, RulesIcon, ShieldIcon, SparkIcon } from "../components/staff/icons";
import { EASE_OUT, fadeUp, MotionRoot, SPRING, staggerParent } from "../components/staff/motion";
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
    <MotionRoot>
    <div className="flex min-h-dvh flex-col bg-slate-50">
      <main className="mx-auto w-full max-w-6xl flex-1 px-4 py-6 sm:px-6">
        <motion.header variants={staggerParent(0.09, 0.05)} initial="hidden" animate="show" className="relative overflow-hidden rounded-3xl bg-gradient-to-br from-brand-800 via-brand-700 to-brand-600 p-6 text-white shadow-card sm:p-10">
          <motion.div
            aria-hidden="true"
            animate={{ scale: [1, 1.12, 1], opacity: [0.7, 1, 0.7] }}
            transition={{ duration: 9, repeat: Infinity, ease: "easeInOut" }}
            className="pointer-events-none absolute -right-24 -top-24 size-80 rounded-full bg-white/10 blur-2xl"
          />
          <motion.div variants={fadeUp} className="relative flex flex-wrap items-center gap-3">
            <img src="/favicon.svg" alt="" className="size-10 rounded-lg bg-white/90 p-1" />
            <span className="text-xl font-bold tracking-tight">OPD Setu</span>
            <span className="rounded-full bg-white/15 px-3 py-0.5 text-sm font-semibold">Voice-first OPDs · Tamil · Hindi · English</span>
          </motion.div>
          <motion.h1 variants={fadeUp} className="relative mt-6 max-w-4xl text-4xl font-extrabold leading-[1.15] tracking-tight sm:text-5xl">
            Speak in your language. Reach the right doctor. Understand your medicine.
          </motion.h1>
          <motion.p variants={fadeUp} className="relative mt-3 text-lg text-brand-100">
            <span lang="ta">உங்கள் மொழியில் பேசுங்கள்.</span> · <span lang="hi">अपनी भाषा में बोलिए।</span>
          </motion.p>
          <motion.p variants={fadeUp} className="relative mt-4 max-w-3xl text-lg text-white/90">
            A bridge for government hospital OPDs: routing and a red-flag stop before the consultation, an evidence-backed summary
            during it, and teach-back after it.
          </motion.p>
          <motion.div variants={fadeUp} className="relative mt-6 flex flex-wrap items-center gap-4">
            <motion.div whileHover={{ y: -2, scale: 1.03 }} whileTap={{ scale: 0.97 }} transition={SPRING}>
              <Link to="/kiosk?sample=paati" className={`${cta} bg-amber-400 text-slate-900 shadow-lg hover:bg-amber-300`}>
                <MicIcon className="size-6" /> Try Paati’s visit
                <motion.span className="inline-flex" animate={{ x: [0, 4, 0] }} transition={{ duration: 1.6, repeat: Infinity, ease: "easeInOut" }}>
                  <ArrowRightIcon className="size-5" />
                </motion.span>
              </Link>
            </motion.div>
            <motion.div whileHover={{ y: -2 }} whileTap={{ scale: 0.97 }} transition={SPRING}>
              <Link to="/desk" className={`${cta} border border-white/50 text-white hover:bg-white/10`}>
                Open the hospital desk
              </Link>
            </motion.div>
            <span className="text-sm text-brand-100">Scripted Tamil patient, age 72. No microphone needed.</span>
          </motion.div>
        </motion.header>

        <motion.section
          aria-label="Architecture"
          initial="hidden"
          whileInView="show"
          viewport={{ once: true, amount: 0.5 }}
          variants={staggerParent(0.5, 0.1)}
          className="mt-5 rounded-2xl border border-line bg-white p-4 shadow-card"
        >
          <ul className="grid gap-3 md:grid-cols-3">
            {LAYERS.map(({ Icon, head, text, cls }, i) => (
              <motion.li key={head} variants={fadeUp} className="relative flex gap-3">
                <motion.span
                  variants={{ hidden: { scale: 0.6 }, show: { scale: [0.6, 1.18, 1], transition: { duration: 0.5, ease: EASE_OUT } } }}
                  className={`flex size-10 shrink-0 items-center justify-center rounded-lg ${cls}`}
                >
                  <Icon className="size-5" />
                </motion.span>
                <span>
                  <span className="block font-bold">{head}.</span>
                  <span className="block text-sm text-muted">{text}</span>
                </span>
                {i < LAYERS.length - 1 && (
                  <motion.span
                    aria-hidden="true"
                    variants={{ hidden: { opacity: 0, x: -8 }, show: { opacity: 1, x: 0, transition: { delay: 0.35, duration: 0.3 } } }}
                    className="absolute -right-3 top-2 hidden md:block"
                  >
                    <ArrowRightIcon className="size-5 text-slate-500" />
                  </motion.span>
                )}
              </motion.li>
            ))}
          </ul>
          <motion.p variants={fadeUp} className="mt-3 flex items-start gap-2 border-t border-slate-100 pt-3 text-sm text-muted">
            <ShieldIcon className="mt-0.5 size-4 shrink-0 text-brand-700" />
            <span>{SAFETY_COPY}</span>
          </motion.p>
        </motion.section>

        <nav aria-label="Accounts" className="mt-5 flex flex-wrap items-center gap-3 text-base">
          <Link to="/kiosk" className="rounded-xl border border-line bg-white px-4 py-2 font-semibold text-brand-800 no-underline shadow-card hover:border-brand-600 hover:bg-brand-50">
            Patient login
          </Link>
          <Link to="/my-visits" className="rounded-xl border border-line bg-white px-4 py-2 font-semibold text-brand-800 no-underline shadow-card hover:border-brand-600 hover:bg-brand-50">
            My visits
          </Link>
          <Link to="/doctor" className="rounded-xl border border-line bg-white px-4 py-2 font-semibold text-brand-800 no-underline shadow-card hover:border-brand-600 hover:bg-brand-50">
            Staff login <span className="font-normal text-muted">(demo PIN 2468)</span>
          </Link>
        </nav>

        <section aria-label="How it works" className="mt-8">
          <h2 className="mb-3 text-2xl font-bold">How it works</h2>
          <motion.ol
            initial="hidden"
            whileInView="show"
            viewport={{ once: true, amount: 0.25 }}
            variants={staggerParent(0.12)}
            className="grid gap-3 sm:grid-cols-2 lg:grid-cols-5"
          >
            {STEPS.map(([title, text], i) => (
              <motion.li key={title} variants={fadeUp} className="rounded-2xl border border-line bg-white p-4 shadow-card">
                <span className="flex size-8 items-center justify-center rounded-full bg-brand-600 text-sm font-bold text-white">{i + 1}</span>
                <p className="mt-2 text-lg font-bold">{title}</p>
                <p className="text-sm text-muted">{text}</p>
              </motion.li>
            ))}
          </motion.ol>
        </section>

        <nav aria-label="Choose a screen" className="mt-8">
          <h2 className="mb-3 text-2xl font-bold">Four screens, one flow</h2>
          <motion.ul
            initial="hidden"
            whileInView="show"
            viewport={{ once: true, amount: 0.15 }}
            variants={staggerParent(0.08)}
            className="grid grid-cols-1 gap-4 md:grid-cols-2"
          >
            {ROLES.map(({ to, title, who, native, description, Icon }) => (
              <motion.li key={to} variants={fadeUp} whileHover={{ y: -4 }} whileTap={{ scale: 0.98 }} transition={SPRING}>
                <Link
                  to={to}
                  className="group flex h-full gap-4 rounded-2xl border border-line bg-white p-5 text-ink no-underline shadow-card transition-[colors,box-shadow] hover:border-brand-600 hover:bg-brand-50 hover:shadow-lg focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-brand-600"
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
              </motion.li>
            ))}
          </motion.ul>
        </nav>

        <div className="mt-8">
          <StatusBanner />
        </div>
      </main>

      <footer className="border-t border-line bg-white">
        <p className="mx-auto max-w-6xl px-4 py-4 text-sm text-muted sm:px-6">
          {SAFETY_COPY} Open this page on <strong>localhost</strong> in Chrome so the microphone works.
        </p>
      </footer>
    </div>
    </MotionRoot>
  );
}

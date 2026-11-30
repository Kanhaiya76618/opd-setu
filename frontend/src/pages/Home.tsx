import { useState, type ComponentType, type KeyboardEvent, type ReactNode, type SVGProps } from "react";
import { AnimatePresence, motion } from "motion/react";
import { Link } from "react-router-dom";
import { BoardIcon, DeskIcon, MicIcon, StethoscopeIcon } from "../components/Icons";
import { AlertIcon, ArrowRightIcon, CheckIcon, DEPT_ICONS, FileTextIcon, InboxIcon, RulesIcon, ShieldIcon } from "../components/staff/icons";
import { fadeUp, MotionRoot, SPRING, staggerParent } from "../components/staff/motion";
import StatusBanner from "../components/StatusBanner";
import { DEPARTMENTS, SAFETY_COPY, type DepartmentId } from "../lib/api";

type WorkspaceTone = "patient" | "doctor" | "desk" | "board";
type RoleId = "patient" | "doctor" | "hospital";

type Icon = ComponentType<SVGProps<SVGSVGElement>>;

interface Workspace {
  to: string;
  title: string;
  audience: string;
  native?: ReactNode;
  description: string;
  action: string;
  tone: WorkspaceTone;
  Icon: Icon;
}

/** Who can open a menu link. Shown as a badge so nobody is surprised by a login screen. */
type Access = "open" | "patient" | "doctor" | "desk" | "demo";

interface RoleMenuItem {
  /** Must be an existing route (see App.tsx); menus never link to features that do not exist. */
  to: string;
  label: string;
  detail: string;
  Icon: Icon;
  access: Access;
}

const ACCESS_LABEL: Record<Access, string> = {
  open: "Open",
  patient: "Mobile sign-in",
  doctor: "Doctor login",
  desk: "Desk PIN",
  demo: "Demo",
};

const DEPT_ORDER: DepartmentId[] = ["general", "paeds", "ent", "dental", "eye", "derm", "ortho", "obg"];

const DOCTOR_DEPT_MENU: RoleMenuItem[] = DEPT_ORDER.map((id) => ({
  to: `/doctor/${id}`,
  label: DEPARTMENTS[id].name.replace(/ \(.*\)/, ""),
  detail: `${DEPARTMENTS[id].room} · queue, summaries, consult and prescription (your own department only)`,
  Icon: DEPT_ICONS[id] as Icon,
  access: "doctor",
}));

interface RoleConfig {
  label: string;
  eyebrow: string;
  title: string;
  native?: ReactNode;
  description: string;
  primary: { to: string; label: string };
  secondary: { to: string; label: string };
  helper?: ReactNode;
  menuTitle: string;
  menu: RoleMenuItem[];
  notice: string;
  noticeTone: "urgent" | "clinical" | "operations";
  Icon: Icon;
}

const ROLE_IDS: RoleId[] = ["patient", "doctor", "hospital"];

const ROLES: Record<RoleId, RoleConfig> = {
  patient: {
    label: "Patient",
    eyebrow: "Patient services",
    title: "Start your OPD visit in the patient’s language.",
    native: (
      <>
        <span lang="ta">உங்கள் மொழியில் பேசுங்கள்.</span> · <span lang="hi">अपनी भाषा में बोलिए।</span>
      </>
    ),
    description: "Speak or type your concern, complete the safety check, and receive a token for the right OPD.",
    primary: { to: "/kiosk", label: "Start OPD visit" },
    secondary: { to: "/my-visits", label: "My visits" },
    helper: <><span>Testing the flow? </span><Link to="/kiosk?sample=paati" className="font-semibold text-clinical-700 underline underline-offset-2">Run a guided sample visit</Link><span> without using a microphone.</span></>,
    menuTitle: "Patient menu",
    menu: [
      { to: "/kiosk", label: "Start a visit", detail: "Sign in with your mobile number, then speak in Tamil, Hindi or English.", Icon: MicIcon, access: "patient" },
      { to: "/my-visits", label: "My visits", detail: "Your tokens, rooms, emergency references and the doctor’s instructions, read aloud.", Icon: FileTextIcon, access: "patient" },
      { to: "/kiosk?sample=paati", label: "Sample visit · Tamil", detail: "Demo visit, no login: watch Paati’s full visit play out without a microphone.", Icon: BoardIcon, access: "demo" },
      { to: "/kiosk?sample=toothache_hi", label: "Sample visit · Hindi", detail: "Demo visit, no login: a toothache routed to the Dental OPD.", Icon: BoardIcon, access: "demo" },
    ],
    notice: "Emergency symptoms? Tell the nearest hospital staff member immediately. The kiosk will also stop and direct urgent cases.",
    noticeTone: "urgent",
    Icon: MicIcon,
  },
  doctor: {
    label: "Doctor",
    eyebrow: "Doctor workspace",
    title: "Review your department queue and approve care plans.",
    description: "See the patient’s own words, a concise clinical summary, consultation notes, and teach-back status in one working view.",
    primary: { to: "/doctor", label: "Open doctor console" },
    secondary: { to: "/doctor/general", label: "General Medicine" },
    menuTitle: "Doctor menu",
    menu: DOCTOR_DEPT_MENU,
    notice: "Clinical summaries and prescriptions remain drafts until the doctor signs off.",
    noticeTone: "clinical",
    Icon: StethoscopeIcon,
  },
  hospital: {
    label: "Hospital",
    eyebrow: "Hospital operations",
    title: "Coordinate OPD flow, safety escalation, and waiting-hall calls.",
    description: "Keep the front desk, nursing team, departments, and public token board aligned through one operational workflow.",
    primary: { to: "/desk", label: "Open hospital desk" },
    secondary: { to: "/board", label: "Open waiting-hall board" },
    menuTitle: "Hospital menu",
    menu: [
      { to: "/desk", label: "Hospital desk", detail: "Emergency counters, red-flag alerts with references, reviews, grievances and the decision trace.", Icon: InboxIcon, access: "desk" },
      { to: "/counter/1", label: "Emergency counter 1", detail: "Focused screen for the staff member at counter 1: the patient’s full handoff.", Icon: AlertIcon, access: "desk" },
      { to: "/counter/2", label: "Emergency counter 2", detail: "Focused screen for the staff member at counter 2.", Icon: AlertIcon, access: "desk" },
      { to: "/counter/3", label: "Emergency counter 3", detail: "Focused screen for the staff member at counter 3.", Icon: AlertIcon, access: "desk" },
      { to: "/board", label: "Waiting-hall board", detail: "Token calls announced in Tamil, Hindi and English. Click once to enable sound.", Icon: BoardIcon, access: "open" },
      { to: "/kiosk?sample=chestpain_ta", label: "Emergency handoff sample", detail: "Demo visit, no login: a chest-pain case stopped at intake and sent to a free emergency counter.", Icon: AlertIcon, access: "demo" },
    ],
    notice: "The hospital desk preserves the decision trace so staff can see what was proposed and what rules decided.",
    noticeTone: "operations",
    Icon: DeskIcon,
  },
};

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

const NOTICE_TONE: Record<RoleConfig["noticeTone"], { card: string; icon: string }> = {
  urgent: { card: "border-danger-700/20 bg-danger-50 text-slate-800", icon: "text-danger-700" },
  clinical: { card: "border-clinical-700/15 bg-clinical-50 text-slate-800", icon: "text-clinical-700" },
  operations: { card: "border-brand-700/15 bg-brand-50 text-slate-800", icon: "text-brand-700" },
};

export default function Home() {
  const [activeRole, setActiveRole] = useState<RoleId>("patient");
  const role = ROLES[activeRole];
  const notice = NOTICE_TONE[role.noticeTone];

  const selectRole = (nextRole: RoleId) => {
    setActiveRole(nextRole);
    window.requestAnimationFrame(() => document.getElementById(`role-tab-${nextRole}`)?.focus());
  };

  const onRoleKeyDown = (event: KeyboardEvent<HTMLButtonElement>, currentRole: RoleId) => {
    const currentIndex = ROLE_IDS.indexOf(currentRole);
    let nextIndex: number | null = null;

    if (event.key === "ArrowRight") nextIndex = (currentIndex + 1) % ROLE_IDS.length;
    if (event.key === "ArrowLeft") nextIndex = (currentIndex - 1 + ROLE_IDS.length) % ROLE_IDS.length;
    if (event.key === "Home") nextIndex = 0;
    if (event.key === "End") nextIndex = ROLE_IDS.length - 1;
    if (nextIndex === null) return;

    event.preventDefault();
    selectRole(ROLE_IDS[nextIndex]);
  };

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
              <a href="#role-selector" className="rounded-md px-3 py-2 text-muted no-underline transition-colors hover:bg-brand-50 hover:text-brand-800">
                Choose role
              </a>
              <a href="#workspaces" className="rounded-md px-3 py-2 text-muted no-underline transition-colors hover:bg-brand-50 hover:text-brand-800">
                All screens
              </a>
              <Link to="/my-visits" className="rounded-md px-3 py-2 text-muted no-underline transition-colors hover:bg-brand-50 hover:text-brand-800">
                My visits
              </Link>
            </nav>
          </div>
        </header>

        <main id="main" className="mx-auto w-full max-w-[1400px] flex-1 px-4 py-6 sm:px-6 sm:py-8">
          <section id="role-selector" aria-labelledby="role-heading" className="overflow-hidden rounded-2xl border border-line bg-white shadow-card scroll-mt-6">
            <div className="border-b border-line bg-slate-50 px-5 py-5 sm:px-7 sm:py-6">
              <p className="text-sm font-bold uppercase tracking-[0.08em] text-brand-700">OPD access</p>
              <h1 id="role-heading" className="mt-1 text-2xl font-bold tracking-tight text-ink sm:text-3xl">Choose your workspace</h1>
              <p className="mt-2 max-w-3xl text-sm leading-6 text-muted">Select Patient, Doctor, or Hospital to see the right actions and labelled menu for that role.</p>
              <div role="tablist" aria-label="Choose an OPD role" className="mt-5 grid grid-cols-3 gap-2 sm:max-w-xl">
                {ROLE_IDS.map((roleId) => {
                  const option = ROLES[roleId];
                  const selected = roleId === activeRole;
                  const OptionIcon = option.Icon;
                  return (
                    <button
                      key={roleId}
                      id={`role-tab-${roleId}`}
                      type="button"
                      role="tab"
                      aria-selected={selected}
                      aria-controls="role-panel"
                      tabIndex={selected ? 0 : -1}
                      onClick={() => setActiveRole(roleId)}
                      aria-label={`${option.label} workspace`}
                      onKeyDown={(event) => onRoleKeyDown(event, roleId)}
                      className={`relative flex min-h-16 min-w-0 flex-col items-center justify-center gap-1 rounded-xl border px-2 py-2 text-center text-xs font-bold transition-colors sm:min-h-18 sm:flex-row sm:gap-2 sm:px-3 sm:text-sm ${
                        selected
                          ? "border-brand-700 bg-brand-700 text-white shadow-sm"
                          : "border-line bg-white text-muted hover:border-brand-600 hover:bg-brand-50 hover:text-brand-800"
                      }`}
                    >
                      <OptionIcon className="size-5 shrink-0" />
                      <span className="leading-tight">{option.label}</span>
                      {selected && <CheckIcon className="size-4 shrink-0" />}
                    </button>
                  );
                })}
              </div>
            </div>

            <div id="role-panel" role="tabpanel" aria-labelledby={`role-tab-${activeRole}`}>
              <AnimatePresence mode="wait" initial={false}>
                <motion.div
                  key={activeRole}
                  initial={{ opacity: 0, y: 8 }}
                  animate={{ opacity: 1, y: 0 }}
                  exit={{ opacity: 0, y: -6 }}
                  transition={{ duration: 0.22 }}
                  className="grid lg:grid-cols-[minmax(0,1.2fr)_minmax(20rem,0.8fr)]"
                >
                  <div className="p-5 sm:p-7">
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="inline-flex items-center gap-2 rounded-full bg-brand-50 px-3 py-1.5 text-sm font-semibold text-brand-800">
                        <role.Icon className="size-4" /> {role.eyebrow}
                      </span>
                      {activeRole === "patient" && <span className="text-sm font-medium text-muted">Voice-first · Tamil · Hindi · English</span>}
                    </div>
                    <h2 className="mt-5 max-w-2xl text-3xl font-bold tracking-tight text-ink sm:text-4xl">{role.title}</h2>
                    {role.native && <p className="mt-3 max-w-2xl text-lg text-muted">{role.native}</p>}
                    <p className="mt-3 max-w-2xl text-lg text-muted">{role.description}</p>
                    <div className="mt-6 flex flex-wrap items-center gap-3">
                      <motion.div whileHover={{ y: -1 }} whileTap={{ scale: 0.98 }} transition={SPRING}>
                        <Link to={role.primary.to} className="inline-flex min-h-12 items-center gap-2 rounded-xl bg-brand-600 px-5 py-3 text-base font-bold text-white no-underline shadow-sm transition-colors hover:bg-brand-700">
                          {role.primary.label} <ArrowRightIcon className="size-5" />
                        </Link>
                      </motion.div>
                      <Link to={role.secondary.to} className="inline-flex min-h-12 items-center rounded-xl border border-line bg-white px-5 py-3 text-base font-semibold text-ink no-underline transition-colors hover:bg-slate-50">
                        {role.secondary.label}
                      </Link>
                    </div>
                    {role.helper && <p className="mt-4 text-sm text-muted">{role.helper}</p>}
                  </div>

                  <aside aria-label={`${role.label} quick access and safety notice`} className="border-t border-line bg-slate-50 p-5 sm:p-7 lg:border-l lg:border-t-0">
                    <nav aria-labelledby={`role-menu-${activeRole}`}>
                      <h3 id={`role-menu-${activeRole}`} className="text-sm font-bold uppercase tracking-[0.08em] text-brand-700">{role.menuTitle}</h3>
                      {activeRole !== "patient" && <p className="mt-1 text-xs text-muted">Staff screens ask for the staff PIN (demo PIN 2468).</p>}
                      <ul className={`mt-3 grid gap-2 ${role.menu.length > 4 ? "sm:grid-cols-2" : ""}`}>
                        {role.menu.map(({ to, label, detail, Icon: ItemIcon, access }) => (
                          <li key={to}>
                            <Link
                              to={to}
                              className="group flex min-h-14 gap-3 rounded-xl border border-transparent p-2.5 text-ink no-underline transition-colors hover:border-line hover:bg-white focus-visible:border-brand-600 focus-visible:bg-white focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-brand-600"
                            >
                              <span aria-hidden="true" className="flex size-9 shrink-0 items-center justify-center rounded-lg bg-white text-brand-700 shadow-sm ring-1 ring-line group-hover:bg-brand-50"><ItemIcon className="size-4" /></span>
                              <span className="min-w-0 flex-1">
                                <span className="flex flex-wrap items-center gap-x-2 gap-y-1">
                                  <span className="font-semibold">{label}</span>
                                  <span className={`rounded-full px-2 py-0.5 text-[11px] font-bold ${access === "doctor" || access === "desk" ? "bg-clinical-50 text-clinical-700" : access === "patient" ? "bg-brand-50 text-brand-700" : "bg-slate-100 text-slate-700"}`}>
                                    {ACCESS_LABEL[access]}
                                  </span>
                                </span>
                                <span className="mt-0.5 block text-sm leading-6 text-muted">{detail}</span>
                              </span>
                              <ArrowRightIcon aria-hidden="true" className="mt-1 size-4 shrink-0 text-muted transition-transform group-hover:translate-x-0.5 motion-reduce:transition-none motion-reduce:group-hover:translate-x-0" />
                            </Link>
                          </li>
                        ))}
                      </ul>
                    </nav>
                    <div className={`mt-5 flex items-start gap-2 rounded-xl border px-3 py-3 text-sm leading-6 ${notice.card}`}>
                      <ShieldIcon className={`mt-0.5 size-5 shrink-0 ${notice.icon}`} />
                      <p>{role.notice}</p>
                    </div>
                  </aside>
                </motion.div>
              </AnimatePresence>
            </div>
          </section>

          <section id="workspaces" aria-labelledby="workspaces-heading" className="mt-8 scroll-mt-6">
            <div className="flex flex-wrap items-end justify-between gap-3">
              <div>
                <p className="text-sm font-bold uppercase tracking-[0.08em] text-brand-700">All OPD screens</p>
                <h2 id="workspaces-heading" className="mt-1 text-2xl font-bold tracking-tight text-ink">Open a workspace directly</h2>
              </div>
              <p className="max-w-xl text-sm leading-6 text-muted">The role selector keeps access simple; these direct links remain available whenever you need a different operational screen.</p>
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

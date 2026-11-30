import { useCallback, useEffect, useState } from "react";
import { AnimatePresence, motion } from "motion/react";
import { Navigate, useLocation, useParams } from "react-router-dom";
import TokenCard from "../../components/TokenCard";
import TracePanel from "../../components/TracePanel";
import { DEPT_ICONS, InboxIcon, PhoneCallIcon, ShieldIcon } from "../../components/staff/icons";
import { Badge, btnPrimary, Card, Connection, EmptyState, ErrorState, SkeletonRows, StaffShell, timeOf, useQueue } from "../../components/staff/ui";
import { SPRING } from "../../components/staff/motion";
import { api, ApiError, DEPARTMENTS, type DepartmentId, type QueueItem, type Session } from "../../lib/api";
import { doctorTitle, useStaffIdentity } from "../../lib/auth";
import Consult from "./Consult";
import PlanBuilder from "./PlanBuilder";
import Summary from "./Summary";

const isDept = (v: string | undefined): v is DepartmentId => !!v && v in DEPARTMENTS;
const short = (id: DepartmentId) => DEPARTMENTS[id].name.replace(/ \(.*\)/, "");

type Tab = "summary" | "consult" | "plan" | "trace";
const TABS: [Tab, string][] = [
  ["summary", "Summary"],
  ["consult", "Consult"],
  ["plan", "Prescription"],
  ["trace", "Agent trace"],
];

function Console({ dept, notice }: { dept: DepartmentId; notice?: string }) {
  const { doctor } = useStaffIdentity();
  const [showNotice, setShowNotice] = useState(!!notice);
  const DeptIcon = DEPT_ICONS[dept];
  const { items, connected, error, reload } = useQueue(dept);
  const [selected, setSelected] = useState<string | null>(null);
  const [tab, setTab] = useState<Tab>("summary");
  const [session, setSession] = useState<Session | null>(null);
  const [callError, setCallError] = useState<string | null>(null);

  const active = items.filter((i) => i.status !== "done");
  const waiting = active
    .filter((i) => i.status === "waiting")
    .sort((a, b) => a.created_at.localeCompare(b.created_at));
  const current: QueueItem | undefined = items.find((i) => i.token === selected);
  const sessionId = current?.session_id;

  const refreshSession = useCallback(() => {
    if (!sessionId) return;
    api.getSession(sessionId).then(setSession, () => undefined);
  }, [sessionId]);

  useEffect(() => {
    setSession(null);
    refreshSession();
  }, [refreshSession]);

  useEffect(() => {
    setSelected(null);
  }, [dept]);

  const call = async (token: string) => {
    setCallError(null);
    try {
      await api.callToken(token);
      setSelected(token);
      setTab("summary");
      reload();
    } catch (e) {
      setCallError(e instanceof ApiError ? e.message : "Could not call the patient");
    }
  };

  const first = waiting[0];

  return (
    <StaffShell
      title={`${short(dept)} · ${DEPARTMENTS[dept].room}`}
      subtitle="Doctor console"
      right={<Connection connected={connected} />}
    >
      {showNotice && notice && (
        <div role="status" className="mb-4 flex items-center gap-3 rounded-xl border border-amber-300 bg-amber-50 px-4 py-2 text-sm text-amber-950">
          <span className="flex-1">{notice}</span>
          <button type="button" onClick={() => setShowNotice(false)} className="rounded px-2 py-1 font-semibold underline focus-visible:outline-2 focus-visible:outline-brand-600">Dismiss</button>
        </div>
      )}
      <section aria-label="Your department" className="mb-4 flex flex-wrap items-center gap-4 rounded-2xl border border-line bg-white p-4 shadow-card">
        <span className="grid size-14 shrink-0 place-items-center rounded-2xl bg-brand-50 text-brand-700"><DeptIcon className="size-8" /></span>
        <div className="min-w-0 flex-1" data-testid="doctor-card">
          <p className="text-xl font-extrabold leading-tight">{doctor ? doctorTitle(doctor.name) : "Doctor"}</p>
          <p className="text-sm text-muted">{short(dept)} · {DEPARTMENTS[dept].room} · you see only your own department's patients</p>
        </div>
        <p data-testid="ai-not-doctor" className="flex max-w-xl items-start gap-2 rounded-xl bg-clinical-50 px-3 py-2 text-sm font-medium text-clinical-700">
          <ShieldIcon className="mt-0.5 size-5 shrink-0" />
          <span><b>The AI is not the doctor.</b> OPD Setu's AI agents only take the history, check safety and route the patient. You review, decide and prescribe.</span>
        </p>
      </section>
      <div className="grid grid-cols-1 gap-4 lg:grid-cols-[21rem_minmax(0,1fr)]">
        <aside className="space-y-3">
          <button
            type="button"
            className={`${btnPrimary} w-full gap-2.5 py-4 text-lg shadow-md`}
            disabled={!first}
            onClick={() => first && void call(first.token)}
          >
            <PhoneCallIcon className="size-5" />
            {first ? (
              <>
                Call next <span className="rounded-md bg-white/20 px-2 font-sans tnum">{first.token}</span>
              </>
            ) : (
              "No one waiting"
            )}
          </button>
          {callError && <ErrorState message={callError} />}
          {error && <ErrorState message={error} onRetry={reload} />}
          <Card title={`Queue (${active.length})`}>
            {active.length === 0 ? (
              <EmptyState icon={<InboxIcon />} title="No patients waiting" hint="New tokens appear here the moment a patient finishes the kiosk." />
            ) : (
              <motion.ul layout className="relative space-y-2">
                <AnimatePresence initial={false} mode="popLayout">
                {active.map((it) => (
                  <motion.li
                    key={it.token}
                    layout
                    initial={{ opacity: 0, x: -32, scale: 0.97 }}
                    animate={{ opacity: 1, x: 0, scale: 1 }}
                    exit={{ opacity: 0, x: 48, scale: 0.95, transition: { duration: 0.2 } }}
                    transition={SPRING}
                  >
                    <button
                      type="button"
                      onClick={() => {
                        setSelected(it.token);
                        setTab("summary");
                      }}
                      aria-pressed={selected === it.token}
                      className={`block w-full rounded-2xl text-left transition-shadow focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-brand-600 ${selected === it.token ? "ring-2 ring-brand-600" : "hover:shadow-md"}`}
                    >
                      <TokenCard
                        token={it.token}
                        department={it.department}
                        room={it.room}
                        status={it.status}
                        highlight={it.status === "called"}
                      />
                    </button>
                    <p className="mt-0.5 flex flex-wrap items-center gap-1.5 px-1 text-xs text-muted">
                      {it.patient_name ?? "Patient"} · {timeOf(it.created_at)}
                      {it.needs_review && <Badge tone="amber">Needs review</Badge>}
                      {it.status === "waiting" && (
                        <button
                          type="button"
                          className="ml-auto rounded px-1 py-0.5 font-semibold text-brand-700 hover:underline focus-visible:outline-2 focus-visible:outline-brand-600"
                          onClick={() => void call(it.token)}
                        >
                          Call
                        </button>
                      )}
                    </p>
                  </motion.li>
                ))}
                </AnimatePresence>
              </motion.ul>
            )}
          </Card>
        </aside>

        <section>
          {!current ? (
            <Card>
              <EmptyState
                icon={<PhoneCallIcon />}
                title="No patient selected"
                hint="Press “Call next” or pick a token from the queue to see the one-screen summary."
              />
            </Card>
          ) : (
            <>
              <div role="tablist" className="mb-3 flex flex-wrap gap-1 border-b border-line">
                {TABS.map(([id, label]) => (
                  <button
                    key={id}
                    type="button"
                    role="tab"
                    aria-selected={tab === id}
                    onClick={() => setTab(id)}
                    className={`relative px-4 py-2.5 text-sm font-semibold transition-colors focus-visible:outline-2 focus-visible:-outline-offset-2 focus-visible:outline-brand-600 ${
                      tab === id ? "text-brand-700" : "text-muted hover:text-ink"
                    }`}
                  >
                    {label}
                    {tab === id && <motion.span layoutId="doctor-tab-underline" transition={SPRING} className="absolute inset-x-0 -bottom-px h-0.5 rounded bg-brand-600" />}
                  </button>
                ))}
              </div>
              <AnimatePresence mode="wait" initial={false}>
              <motion.div
                key={`${current.token}-${tab}`}
                initial={{ opacity: 0, y: 8 }}
                animate={{ opacity: 1, y: 0 }}
                exit={{ opacity: 0, transition: { duration: 0.1 } }}
                transition={{ duration: 0.22 }}
              >
              {tab === "summary" && <Summary item={current} session={session} />}
              {tab === "consult" &&
                (session ? (
                  <Consult sessionId={current.session_id} lang={session.language} />
                ) : (
                  <Card>
                    <SkeletonRows rows={4} />
                  </Card>
                ))}
              {tab === "plan" &&
                (session ? (
                  <PlanBuilder session={session} onChanged={refreshSession} />
                ) : (
                  <Card>
                    <SkeletonRows rows={4} />
                  </Card>
                ))}
              {tab === "trace" && (
                <Card title="What the agents did for this patient">
                  <TracePanel sessionId={current.session_id} />
                </Card>
              )}
              </motion.div>
              </AnimatePresence>
            </>
          )}
        </section>
      </div>
    </StaffShell>
  );
}

export default function Doctor() {
  const { dept } = useParams();
  const location = useLocation();
  const { doctor } = useStaffIdentity();
  const own = doctor?.department as DepartmentId | undefined;
  if (!own || !isDept(own)) {
    return (
      <StaffShell title="Doctor console">
        <ErrorState message="Your account has no department. Please log in again." />
      </StaffShell>
    );
  }
  // A doctor is locked to their own department: anything else redirects with a small notice.
  if (dept !== own) {
    const wrong = dept && isDept(dept) ? ` ${short(dept)} belongs to another doctor.` : "";
    return <Navigate to={`/doctor/${own}`} replace state={{ notice: `You are logged in for ${short(own)}.${wrong} Showing your own department.` }} />;
  }
  const notice = (location.state as { notice?: string } | null)?.notice;
  return <Console dept={own} notice={notice} />;
}

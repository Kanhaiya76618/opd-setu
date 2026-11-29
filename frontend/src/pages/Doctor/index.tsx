import { useCallback, useEffect, useState } from "react";
import { AnimatePresence, motion } from "motion/react";
import { Link, Navigate, useNavigate, useParams } from "react-router-dom";
import TokenCard from "../../components/TokenCard";
import TracePanel from "../../components/TracePanel";
import { DEPT_ICONS, InboxIcon, PhoneCallIcon } from "../../components/staff/icons";
import { Badge, btnPrimary, Card, Connection, EmptyState, ErrorState, SkeletonRows, StaffShell, timeOf, useQueue } from "../../components/staff/ui";
import { SPRING, fadeUp, staggerParent } from "../../components/staff/motion";
import { api, ApiError, DEPARTMENTS, type DepartmentId, type QueueItem, type Session } from "../../lib/api";
import Consult from "./Consult";
import PlanBuilder from "./PlanBuilder";
import Summary from "./Summary";

const DEPT_IDS = Object.keys(DEPARTMENTS) as DepartmentId[];
const isDept = (v: string | undefined): v is DepartmentId => !!v && v in DEPARTMENTS;
const short = (id: DepartmentId) => DEPARTMENTS[id].name.replace(/ \(.*\)/, "");

function Picker() {
  const { items } = useQueue();
  return (
    <StaffShell title="Doctor console" subtitle="Choose your department">
      <motion.div variants={staggerParent(0.05)} initial="hidden" animate="show" className="grid grid-cols-2 gap-4 md:grid-cols-4">
        {DEPT_IDS.map((id) => {
          const Icon = DEPT_ICONS[id];
          return (
            <motion.div key={id} variants={fadeUp} whileHover={{ y: -4 }} whileTap={{ scale: 0.97 }} transition={SPRING}>
            <Link
              to={`/doctor/${id}`}
              className="group flex h-full flex-col items-center gap-2 rounded-2xl border border-line bg-white p-6 text-center text-ink no-underline shadow-card transition hover:border-brand-600 hover:bg-brand-50 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-brand-600"
            >
              <Icon className="size-12 text-brand-700" />
              <span className="text-lg font-bold">{short(id)}</span>
              <span className="rounded-full bg-slate-100 px-3 py-0.5 text-sm font-semibold text-slate-700 group-hover:bg-white">
                {DEPARTMENTS[id].room}
              </span>
              <span className="text-sm text-muted tnum">
                <b className="text-ink">{items.filter((i) => i.department === id && i.status === "waiting").length}</b> waiting
              </span>
            </Link>
            </motion.div>
          );
        })}
      </motion.div>
    </StaffShell>
  );
}

type Tab = "summary" | "consult" | "plan" | "trace";
const TABS: [Tab, string][] = [
  ["summary", "Summary"],
  ["consult", "Consult"],
  ["plan", "Prescription"],
  ["trace", "Agent trace"],
];

function Console({ dept }: { dept: DepartmentId }) {
  const navigate = useNavigate();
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
      right={
        <div className="flex items-center gap-3">
          <Connection connected={connected} />
          <select
            aria-label="Department"
            value={dept}
            onChange={(e) => navigate(`/doctor/${e.target.value}`)}
            className="rounded-lg border border-line bg-white px-2 py-1.5 text-sm"
          >
            {DEPT_IDS.map((id) => (
              <option key={id} value={id}>
                {short(id)}
              </option>
            ))}
          </select>
        </div>
      }
    >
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
                Call next <span className="rounded-md bg-white/20 px-2 font-mono tnum">{first.token}</span>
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
  if (!dept) return <Picker />;
  if (!isDept(dept)) return <Navigate to="/doctor" replace />;
  return <Console dept={dept} />;
}

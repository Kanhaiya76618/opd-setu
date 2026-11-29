import { useCallback, useEffect, useState } from "react";
import { Link, Navigate, useNavigate, useParams } from "react-router-dom";
import TokenCard from "../../components/TokenCard";
import TracePanel from "../../components/TracePanel";
import { DEPT_ICONS, InboxIcon, PhoneCallIcon } from "../../components/staff/icons";
import { Badge, btnPrimary, Card, Connection, EmptyState, ErrorState, SkeletonRows, StaffShell, timeOf, useQueue } from "../../components/staff/ui";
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
      <div className="grid grid-cols-2 gap-4 md:grid-cols-4">
        {DEPT_IDS.map((id) => {
          const Icon = DEPT_ICONS[id];
          return (
            <Link
              key={id}
              to={`/doctor/${id}`}
              className="group flex flex-col items-center gap-2 rounded-2xl border border-line bg-white p-6 text-center text-ink no-underline shadow-card transition hover:border-brand-600 hover:bg-brand-50"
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
          );
        })}
      </div>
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
              <ul className="space-y-2">
                {active.map((it) => (
                  <li key={it.token}>
                    <button
                      type="button"
                      onClick={() => {
                        setSelected(it.token);
                        setTab("summary");
                      }}
                      className={`block w-full rounded-2xl text-left ${selected === it.token ? "ring-2 ring-brand-600" : ""}`}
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
                          className="ml-auto font-semibold text-brand-700 hover:underline"
                          onClick={() => void call(it.token)}
                        >
                          Call
                        </button>
                      )}
                    </p>
                  </li>
                ))}
              </ul>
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
                    className={`-mb-px border-b-2 px-4 py-2.5 text-sm font-semibold transition-colors ${
                      tab === id ? "border-brand-600 text-brand-700" : "border-transparent text-muted hover:text-ink"
                    }`}
                  >
                    {label}
                  </button>
                ))}
              </div>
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

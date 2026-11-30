// Role-aware gate for staff screens. /doctor needs a doctor login; /desk and /counter/:id need the
// desk login. A wrong-role session is never silently logged out: it gets a clear message and a
// "Switch account" button. The role and doctor are stored beside the token and refreshed from
// /api/staff/me on load.

import { useEffect, useState, type ReactNode } from "react";
import { Link } from "react-router-dom";
import { motion } from "motion/react";
import Keypad from "../Keypad";
import { api, ApiError, SAFETY_COPY } from "../../lib/api";
import { doctorTitle, setStaffSession, setStaffToken, useStaffIdentity, useStaffToken, type StaffDoctor, type StaffRole } from "../../lib/auth";
import { MotionRoot, SPRING } from "./motion";

const PIN_MAX = 8;

const DEMO_DOCTORS: [string, string, string][] = [
  ["Meena", "General", "1111"],
  ["Arjun", "Paeds", "2222"],
  ["Farah", "ENT", "3333"],
  ["Ravi", "Dental", "4444"],
  ["Lakshmi", "Eye", "5555"],
  ["Sanjay", "Skin", "6666"],
  ["Anita", "Ortho", "7777"],
  ["Priya", "OBG", "8888"],
];

const ROLE_LABEL: Record<StaffRole, string> = { doctor: "doctor", desk: "hospital desk" };

function Frame({ children }: { children: ReactNode }) {
  return (
    <MotionRoot>
      <div className="flex min-h-dvh flex-col bg-slate-50">
        <header className="border-b border-line bg-white">
          <div className="mx-auto flex max-w-xl items-center px-4 py-3">
            <Link to="/" className="flex items-center gap-2 font-bold text-brand-700 no-underline">
              <img src="/favicon.svg" alt="" className="size-7" />
              OPD Setu
            </Link>
          </div>
        </header>
        <main id="main" className="mx-auto flex w-full max-w-md flex-1 flex-col items-center gap-4 px-4 py-8">
          {children}
          <p className="text-center text-xs text-muted">{SAFETY_COPY}</p>
        </main>
      </div>
    </MotionRoot>
  );
}

const card = "flex w-full flex-col items-center gap-4 rounded-3xl border border-line bg-white p-6 shadow-card";
const bigBtn =
  "flex min-h-16 w-full items-center justify-center rounded-2xl border-2 border-brand-700 bg-white px-5 py-3 text-xl font-bold text-brand-800 transition-colors hover:bg-brand-50 focus-visible:outline-3 focus-visible:outline-offset-2 focus-visible:outline-brand-600";

function DemoAccounts() {
  return (
    <details className="w-full rounded-2xl border border-line bg-white p-4 text-sm">
      <summary className="cursor-pointer font-semibold text-brand-800 focus-visible:outline-2 focus-visible:outline-brand-600">Demo accounts for judges</summary>
      <p className="mt-2 text-muted">Prototype PINs, shown only for evaluation.</p>
      <dl className="mt-2 grid grid-cols-[1fr_auto] gap-x-4 gap-y-1">
        <dt className="font-semibold">Hospital desk</dt>
        <dd className="font-mono font-bold tnum">2468</dd>
        {DEMO_DOCTORS.map(([n, d, pin]) => (
          <div key={pin} className="contents">
            <dt>Dr. {n} <span className="text-muted">({d})</span></dt>
            <dd className="font-mono font-bold tnum">{pin}</dd>
          </div>
        ))}
      </dl>
    </details>
  );
}

function PinPad({ title, subtitle, onSubmit, onBack }: { title: string; subtitle?: string; onSubmit: (pin: string) => Promise<void>; onBack: () => void }) {
  const [pin, setPin] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const submit = async () => {
    if (pin.length < 4 || busy) return;
    setBusy(true);
    setError(null);
    try {
      await onSubmit(pin);
    } catch (e) {
      setPin("");
      setError(
        e instanceof ApiError && (e.status === 401 || e.code === "invalid_pin")
          ? "Wrong PIN. Please try again."
          : e instanceof ApiError
            ? e.message
            : "Cannot reach the server. Is the backend running?",
      );
    } finally {
      setBusy(false);
    }
  };

  return (
    <motion.form
      initial={{ opacity: 0, y: 12 }}
      animate={{ opacity: 1, y: 0 }}
      transition={SPRING}
      onSubmit={(e) => {
        e.preventDefault();
        void submit();
      }}
      className={card}
      aria-label={title}
    >
      <h1 className="text-center text-2xl font-extrabold">{title}</h1>
      {subtitle && <p className="-mt-2 text-center text-sm text-muted">{subtitle}</p>}
      <div role="status" aria-label={`${pin.length} digits entered`} className="flex min-h-14 items-center gap-3 rounded-2xl border-2 border-line bg-slate-50 px-6 py-3">
        {pin.length === 0 ? <span className="text-lg text-muted">Enter PIN</span> : Array.from(pin).map((_, i) => <span key={i} className="size-4 rounded-full bg-brand-700" />)}
      </div>
      {error && (
        <p role="alert" className="w-full rounded-xl border-2 border-red-700 bg-red-50 px-4 py-2 text-center text-base font-semibold text-red-800">
          {error}
        </p>
      )}
      <Keypad large disabled={busy} onDigit={(d) => setPin((p) => (p.length < PIN_MAX ? p + d : p))} onBackspace={() => setPin((p) => p.slice(0, -1))} onClear={() => setPin("")} />
      <button type="submit" disabled={pin.length < 4 || busy} className="min-h-14 w-full max-w-xs rounded-2xl bg-brand-700 px-6 py-3 text-xl font-bold text-white shadow hover:bg-brand-600 disabled:opacity-50">
        {busy ? "Checking…" : "Log in"}
      </button>
      <button type="button" onClick={onBack} className="rounded px-2 py-1 text-sm font-semibold text-brand-700 hover:underline focus-visible:outline-2 focus-visible:outline-brand-600">
        Back
      </button>
    </motion.form>
  );
}

export function LoginScreen({ required }: { required?: StaffRole }) {
  const [role, setRole] = useState<StaffRole | null>(null);
  const [doctors, setDoctors] = useState<StaffDoctor[] | null>(null);
  const [doctorsError, setDoctorsError] = useState<string | null>(null);
  const [picked, setPicked] = useState<StaffDoctor | null>(null);

  useEffect(() => {
    if (role !== "doctor" || doctors) return;
    const ctl = new AbortController();
    setDoctorsError(null);
    api.staffDoctors(ctl.signal).then(setDoctors, (e: unknown) => {
      if (!ctl.signal.aborted) setDoctorsError(e instanceof Error ? e.message : "Cannot load the doctors list");
    });
    return () => ctl.abort();
  }, [role, doctors]);

  const login = async (body: Parameters<typeof api.staffLogin>[0]) => {
    const r = await api.staffLogin(body);
    setStaffSession(r.token, r.role, r.doctor ?? null);
  };

  let body: ReactNode;
  if (role === "desk") {
    body = <PinPad title="Hospital desk PIN" subtitle="For hospital desk and emergency-counter staff." onSubmit={(pin) => login({ role: "desk", pin })} onBack={() => setRole(null)} />;
  } else if (role === "doctor" && picked) {
    body = (
      <PinPad
        title={`PIN for ${doctorTitle(picked.name)}`}
        subtitle={`${picked.department_name} · ${picked.room}`}
        onSubmit={(pin) => login({ role: "doctor", doctor_id: picked.id, pin })}
        onBack={() => setPicked(null)}
      />
    );
  } else if (role === "doctor") {
    body = (
      <section className={card} aria-labelledby="pick-doctor">
        <h1 id="pick-doctor" className="text-2xl font-extrabold">Choose your name</h1>
        {doctorsError && (
          <p role="alert" className="w-full rounded-xl border-2 border-red-700 bg-red-50 px-4 py-2 text-center text-base font-semibold text-red-800">
            {doctorsError}
          </p>
        )}
        {doctors === null && !doctorsError && <p role="status" className="text-muted">Loading doctors…</p>}
        <ul className="w-full space-y-2">
          {doctors?.map((d) => (
            <li key={d.id}>
              <button type="button" onClick={() => setPicked(d)} className="flex min-h-16 w-full flex-col items-start rounded-2xl border-2 border-line bg-white px-4 py-2 text-left transition-colors hover:border-brand-600 hover:bg-brand-50 focus-visible:outline-3 focus-visible:outline-offset-2 focus-visible:outline-brand-600">
                <span className="text-lg font-bold">{doctorTitle(d.name)}</span>
                <span className="text-sm text-muted">{d.department_name} · {d.room}</span>
              </button>
            </li>
          ))}
        </ul>
        <button type="button" onClick={() => setRole(null)} className="rounded px-2 py-1 text-sm font-semibold text-brand-700 hover:underline focus-visible:outline-2 focus-visible:outline-brand-600">
          Back
        </button>
      </section>
    );
  } else {
    body = (
      <section className={card} aria-labelledby="staff-login">
        <h1 id="staff-login" className="text-2xl font-extrabold">Staff login</h1>
        <p className="-mt-2 text-center text-sm text-muted">
          {required ? `This screen needs a ${ROLE_LABEL[required]} login.` : "Doctor console and hospital desk are for hospital staff."}
        </p>
        <button type="button" onClick={() => setRole("doctor")} className={`${bigBtn} ${required === "doctor" ? "ring-4 ring-brand-200" : ""}`}>
          I am a doctor
        </button>
        <button type="button" onClick={() => setRole("desk")} className={`${bigBtn} ${required === "desk" ? "ring-4 ring-brand-200" : ""}`}>
          I am hospital desk staff
        </button>
      </section>
    );
  }
  return (
    <Frame>
      {body}
      <DemoAccounts />
    </Frame>
  );
}

function WrongRole({ required, actual }: { required: StaffRole; actual: StaffRole }) {
  return (
    <Frame>
      <section role="alert" className={card}>
        <h1 className="text-center text-2xl font-extrabold">This screen is for {ROLE_LABEL[required]} staff</h1>
        <p className="text-center text-base text-muted">
          You are logged in as {ROLE_LABEL[actual]} staff. Switch account to open this screen. You have not been logged out.
        </p>
        <button type="button" onClick={() => setStaffToken(null)} className="min-h-14 w-full rounded-2xl bg-brand-700 px-6 py-3 text-xl font-bold text-white hover:bg-brand-600 focus-visible:outline-3 focus-visible:outline-offset-2 focus-visible:outline-brand-600">
          Switch account
        </button>
        <Link to={actual === "doctor" ? "/doctor" : "/desk"} className="rounded px-2 py-1 text-sm font-semibold text-brand-700 hover:underline">
          Go to my own screen
        </Link>
      </section>
    </Frame>
  );
}

export default function StaffGate({ role: required, children }: { role: StaffRole; children: ReactNode }) {
  const token = useStaffToken();
  const { role } = useStaffIdentity();
  const [checking, setChecking] = useState(!!token);
  const [failed, setFailed] = useState<string | null>(null);

  // Refresh role and doctor from the server on load (also validates the token).
  useEffect(() => {
    if (!token) {
      setChecking(false);
      return;
    }
    const ctl = new AbortController();
    setChecking(!role);
    setFailed(null);
    api.staffMe(ctl.signal).then(
      (me) => {
        setStaffSession(token, me.role, me.doctor ?? null);
        setChecking(false);
      },
      (e: unknown) => {
        if (ctl.signal.aborted) return;
        if (e instanceof ApiError && e.status === 401) return; // api.ts cleared the token
        if (role) setChecking(false); // keep working offline from the stored identity
        else setFailed(e instanceof Error ? e.message : "Cannot reach the server");
      },
    );
    return () => ctl.abort();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [token]);

  if (!token) return <LoginScreen required={required} />;
  if (failed)
    return (
      <Frame>
        <section role="alert" className={card}>
          <p className="text-center font-semibold text-red-800">{failed}</p>
          <button type="button" onClick={() => setStaffToken(null)} className={bigBtn}>Log in again</button>
        </section>
      </Frame>
    );
  if (checking || !role)
    return (
      <Frame>
        <p role="status" className="text-lg text-muted">Checking your login…</p>
      </Frame>
    );
  if (role !== required) return <WrongRole required={required} actual={role} />;
  return <>{children}</>;
}

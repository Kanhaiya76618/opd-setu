// "My visits": the logged-in patient's past visits, with the doctor's instructions in their own
// language and a Play button (the same TTS engine the kiosk uses).

import { useCallback, useEffect, useRef, useState } from "react";
import { motion, MotionConfig } from "motion/react";
import { Link } from "react-router-dom";
import { api, DEPARTMENTS, SAFETY_COPY, type Language, type PatientMe, type PatientVisit } from "../lib/api";
import { doctorTitle, setPatientName, setPatientToken, usePatientToken } from "../lib/auth";
import { speak, stopSpeech } from "../lib/speech";
import { PlayIcon } from "../components/kiosk/icons";

function detectLang(text: string): Language {
  if (/[஀-௿]/.test(text)) return "ta";
  if (/[ऀ-ॿ]/.test(text)) return "hi";
  return "en";
}

function TeachBack({ v }: { v: PatientVisit }) {
  if (!v.instructions_native && !v.instructions_en) return null;
  if (v.teachback_passed) return <span className="rounded-full bg-emerald-100 px-3 py-1 text-base font-semibold text-emerald-800">Teach-back passed: understood</span>;
  return <span className="rounded-full bg-amber-100 px-3 py-1 text-base font-semibold text-amber-900">Teach-back not completed</span>;
}

function VisitCard({ v, playing, onPlay }: { v: PatientVisit; playing: boolean; onPlay: () => void }) {
  const dept = v.department ? DEPARTMENTS[v.department]?.name : null;
  const native = v.instructions_native;
  const lang = native ? detectLang(native) : "en";
  return (
    <motion.li layout initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} className="rounded-3xl border-2 border-line bg-white p-5 shadow-card">
      <div className="flex flex-wrap items-center gap-2">
        <p className="text-lg font-bold">{new Date(v.created_at).toLocaleString()}</p>
        {v.emergency_ref && (
          <span className="rounded-full bg-red-700 px-3 py-1 font-sans text-base font-extrabold text-white tnum">Emergency {v.emergency_ref}</span>
        )}
        <span className="ml-auto text-sm text-muted">Status: {v.stage}</span>
      </div>
      <dl className="mt-2 grid gap-x-6 gap-y-1 text-lg sm:grid-cols-3">
        <div><dt className="text-sm font-semibold uppercase text-muted">Department</dt><dd>{dept ?? (v.emergency_ref ? "Emergency (Counter 1)" : "-")}</dd></div>
        <div><dt className="text-sm font-semibold uppercase text-muted">Token</dt><dd className="font-sans font-bold tnum">{v.token ?? "-"}</dd></div>
        <div><dt className="text-sm font-semibold uppercase text-muted">Room</dt><dd>{v.room ?? "-"}</dd></div>
      </dl>
      {v.red_flags.length > 0 && (
        <p className="mt-2 text-base text-red-800">Red flags: {v.red_flags.map((r) => r.label_en).join(", ")}</p>
      )}
      {v.summary_en && <p className="mt-2 text-base text-slate-700">{v.summary_en}</p>}
      {(native || v.instructions_en) && (
        <div className="mt-3 rounded-2xl bg-brand-50 p-4">
          <p className="text-sm font-bold uppercase text-brand-800">Doctor's instructions</p>
          <p className="mt-1 text-base font-semibold text-brand-900" data-testid="prescribed-by">
            {v.approved_by_name ? `Prescribed by ${doctorTitle(v.approved_by_name)}${dept ? ` (${dept.replace(/ \(.*\)/, "")})` : ""}. ` : ""}OPD Setu's AI helps with intake only; your doctor decides your treatment.
          </p>
          {native && <p lang={lang} className="mt-1 text-2xl leading-snug">{native}</p>}
          {v.instructions_en && <p className="mt-1 text-base text-muted">{v.instructions_en}</p>}
          <div className="mt-3 flex flex-wrap items-center gap-3">
            {native && (
              <button type="button" onClick={onPlay} aria-pressed={playing} className="inline-flex min-h-14 items-center gap-2 rounded-2xl bg-brand-700 px-5 py-2 text-xl font-bold text-white hover:bg-brand-600">
                <PlayIcon className="size-6" /> {playing ? "Stop" : "Play"}
              </button>
            )}
            <TeachBack v={v} />
          </div>
        </div>
      )}
    </motion.li>
  );
}

export default function MyVisits() {
  const token = usePatientToken();
  const [me, setMe] = useState<PatientMe | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [playing, setPlaying] = useState<string | null>(null);
  const ctl = useRef<AbortController | null>(null);

  useEffect(() => {
    if (!token) return;
    let live = true;
    setError(null);
    api.patientMe().then(
      (m) => live && setMe(m),
      (e: unknown) => live && setError(e instanceof Error ? e.message : "Could not load your visits"),
    );
    return () => {
      live = false;
    };
  }, [token]);

  useEffect(() => () => {
    ctl.current?.abort();
    stopSpeech();
  }, []);

  const play = useCallback(async (v: PatientVisit) => {
    if (!v.instructions_native) return;
    ctl.current?.abort();
    stopSpeech();
    if (playing === v.session_id) {
      setPlaying(null);
      return;
    }
    const c = new AbortController();
    ctl.current = c;
    setPlaying(v.session_id);
    try {
      await speak(v.instructions_native, detectLang(v.instructions_native), { rate: 0.85, signal: c.signal });
    } finally {
      if (ctl.current === c) setPlaying(null);
    }
  }, [playing]);

  const logout = () => {
    api.patientLogout().catch(() => undefined);
    setPatientToken(null);
    setPatientName(null);
    setMe(null);
  };

  return (
    <MotionConfig reducedMotion="user">
      <div data-kiosk className="flex min-h-dvh flex-col bg-gradient-to-b from-brand-50 via-white to-white">
        <header className="border-b-2 border-line bg-white/95">
          <div className="mx-auto flex max-w-3xl flex-wrap items-center gap-3 px-4 py-3">
            <Link to="/" className="flex items-center gap-2 text-xl font-bold text-brand-700 no-underline">
              <img src="/favicon.svg" alt="" className="size-8" />
              OPD Setu
            </Link>
            <span className="flex-1" />
            <Link to="/kiosk" className="min-h-12 rounded-xl border-2 border-brand-600 px-4 py-2 text-lg font-semibold text-brand-800 no-underline hover:bg-brand-50">Kiosk</Link>
            {token && <button type="button" onClick={logout} className="min-h-12 rounded-xl border-2 border-slate-500 bg-white px-4 py-2 text-lg font-semibold hover:bg-slate-50">Logout</button>}
          </div>
        </header>
        <main className="mx-auto w-full max-w-3xl flex-1 px-4 py-6">
          <h1 className="text-3xl font-extrabold">
            My visits <span lang="ta" className="text-xl text-muted">என் வருகைகள்</span> <span lang="hi" className="text-xl text-muted">मेरी विज़िट</span>
          </h1>
          {!token ? (
            <div className="mt-6 rounded-3xl border-2 border-line bg-white p-6 text-center">
              <p className="text-xl">Please log in with your mobile number to see your visits.</p>
              <Link to="/kiosk" className="mt-4 inline-flex min-h-14 items-center rounded-2xl bg-brand-700 px-6 py-3 text-xl font-bold text-white no-underline hover:bg-brand-600">Patient login</Link>
            </div>
          ) : error ? (
            <p role="alert" className="mt-6 rounded-2xl border-2 border-red-700 bg-red-50 px-5 py-3 text-lg text-red-800">{error}</p>
          ) : !me ? (
            <p role="status" className="mt-6 text-xl text-muted">Loading…</p>
          ) : (
            <>
              <p className="mt-1 text-xl text-muted">{me.patient.name} · {me.patient.mobile_masked}</p>
              {me.visits.length === 0 ? (
                <p className="mt-6 rounded-2xl bg-white p-6 text-xl text-muted">No visits yet. Start one at the kiosk.</p>
              ) : (
                <ul className="mt-4 space-y-4">
                  {me.visits.map((v) => (
                    <VisitCard key={v.session_id} v={v} playing={playing === v.session_id} onPlay={() => void play(v)} />
                  ))}
                </ul>
              )}
            </>
          )}
        </main>
        <footer className="border-t-2 border-line bg-surface">
          <p className="mx-auto max-w-3xl px-4 py-3 text-center text-sm text-muted">{SAFETY_COPY}</p>
        </footer>
      </div>
    </MotionConfig>
  );
}

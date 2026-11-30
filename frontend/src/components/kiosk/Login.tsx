// Patient login screen: shown before language and consent. Big mobile keypad, name typed or
// spoken, "Continue" or "Continue without number (guest)". Backend stores only the masked mobile.

import { useState } from "react";
import { motion } from "motion/react";
import Keypad from "../Keypad";
import { api, ApiError, LANGUAGES, type Language } from "../../lib/api";
import { setPatientName, setPatientToken } from "../../lib/auth";
import { MicIcon } from "./icons";
import { S, SERVER_DOWN } from "./i18n";
import type { Voice } from "./useVoice";

const LANGS: Language[] = ["ta", "hi", "en"];

function Label({ k }: { k: keyof typeof S }) {
  const m = S[k] as Record<Language, string>;
  return (
    <span className="block text-center">
      <span className="text-2xl font-bold text-brand-800 sm:text-3xl">
        <span lang="ta">{m.ta}</span> · <span lang="hi">{m.hi}</span> · {m.en}
      </span>
    </span>
  );
}

export default function PatientLogin({ voice, noMic, onDone }: { voice: Voice; noMic: boolean; onDone: () => void }) {
  const [mobile, setMobile] = useState("");
  const [name, setName] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const ready = mobile.length === 10 && name.trim().length > 0;

  const speakName = async (lang: Language) => {
    const r = await voice.listenOnce(true, lang);
    if (r?.text) setName(r.text.trim());
  };

  const submit = async () => {
    if (!ready || busy) return;
    setBusy(true);
    setError(null);
    try {
      const r = await api.patientLogin(mobile, name.trim());
      setPatientToken(r.token);
      setPatientName(r.patient.name);
      onDone();
    } catch (e) {
      setError(e instanceof ApiError && e.status < 500 ? e.message : SERVER_DOWN.en);
    } finally {
      setBusy(false);
    }
  };

  return (
    <motion.form
      onSubmit={(e) => {
        e.preventDefault();
        void submit();
      }}
      initial={{ opacity: 0, y: 12 }}
      animate={{ opacity: 1, y: 0 }}
      className="flex w-full max-w-xl flex-col items-center gap-5"
    >
      <div className="flex w-full flex-col items-center gap-2">
        <label htmlFor="mobile" className="w-full"><Label k="loginMobile" /></label>
        <input
          id="mobile"
          inputMode="numeric"
          autoComplete="tel-national"
          pattern="[0-9]{10}"
          maxLength={10}
          value={mobile}
          onChange={(e) => setMobile(e.target.value.replace(/\D/g, "").slice(0, 10))}
          placeholder="__________"
          className="w-full rounded-2xl border-4 border-brand-700 bg-white px-4 py-3 text-center font-mono text-4xl font-bold tracking-[0.2em] focus-visible:outline-3 focus-visible:outline-brand-600"
        />
        <p className="text-base text-muted">{mobile.length}/10</p>
        <Keypad large onDigit={(d) => setMobile((m) => (m.length < 10 ? m + d : m))} onBackspace={() => setMobile((m) => m.slice(0, -1))} onClear={() => setMobile("")} />
      </div>

      <div className="flex w-full flex-col items-center gap-2">
        <label htmlFor="pname" className="w-full"><Label k="loginName" /></label>
        <input
          id="pname"
          value={name}
          autoComplete="name"
          onChange={(e) => setName(e.target.value)}
          className="w-full rounded-2xl border-4 border-brand-700 bg-white px-4 py-3 text-center text-3xl font-semibold focus-visible:outline-3 focus-visible:outline-brand-600"
        />
        {!noMic && (
          <div className="flex flex-wrap justify-center gap-2" role="group" aria-label={S.loginSpeak.en}>
            {LANGS.map((l) => (
              <button
                key={l}
                type="button"
                disabled={voice.state === "listening"}
                onClick={() => void speakName(l)}
                className="inline-flex min-h-14 items-center gap-2 rounded-full border-2 border-brand-600 bg-white px-5 py-2 text-xl font-semibold text-brand-700 hover:bg-brand-50"
              >
                <MicIcon className={`size-6 ${voice.state === "listening" ? "animate-pulse text-amber-600" : ""}`} />
                <span lang={l}>{LANGUAGES[l].label}</span>
              </button>
            ))}
          </div>
        )}
        {voice.state === "listening" && <p className="text-lg text-muted">{voice.caption || "Listening…"}</p>}
        {voice.notice && <div role="alert" className="w-full rounded-2xl border-2 border-amber-500 bg-amber-50 px-5 py-3 text-lg text-amber-900">{voice.notice}</div>}
      </div>

      {error && <p role="alert" className="w-full rounded-2xl border-2 border-red-700 bg-red-50 px-5 py-3 text-lg text-red-800">{error}</p>}

      <button
        type="submit"
        disabled={!ready || busy}
        className="min-h-20 w-full rounded-3xl border-4 border-brand-800 bg-brand-700 px-6 py-4 text-3xl font-black text-white shadow-lg hover:bg-brand-600 disabled:opacity-50"
      >
        <span lang="ta">{S.loginContinue.ta}</span> · <span lang="hi">{S.loginContinue.hi}</span> · {S.loginContinue.en}
      </button>
      <button
        type="button"
        onClick={onDone}
        className="min-h-16 w-full rounded-3xl border-2 border-brand-600 bg-white px-6 py-3 text-xl font-semibold text-brand-800 hover:bg-brand-50"
      >
        <span className="block"><span lang="ta">{S.loginGuest.ta}</span></span>
        <span className="block"><span lang="hi">{S.loginGuest.hi}</span></span>
        <span className="block text-base text-muted">{S.loginGuest.en}</span>
      </button>
    </motion.form>
  );
}

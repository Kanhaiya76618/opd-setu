// Patient kiosk (docs/ARCHITECTURE.md section 2). The whole flow is driven by the backend
// Session.stage and Session.prompt; this page only speaks, listens, sends and renders.

import { useCallback, useEffect, useRef, useState, type ReactNode } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { AnimatePresence, MotionConfig, motion } from "motion/react";
import HoldToTalk from "../../components/HoldToTalk";
import TracePanel from "../../components/TracePanel";
import KioskStyles from "../../components/kiosk/KioskStyles";
import PatientLogin from "../../components/kiosk/Login";
import { CivicOffers, EligibilityFlow, FeedbackFlow } from "../../components/kiosk/Civic";
import {
  BigButton,
  Bi,
  DrawCheck,
  EmergencyScreen,
  PromptCard,
  ReadbackCard,
  StageProgress,
  TeachbackBanner,
  TeachbackScreen,
  TokenScreen,
  YesNoButtons,
  ChoiceButtons,
} from "../../components/kiosk/Screens";
import { ChevronIcon, PlayIcon, TraceIcon, MicIcon } from "../../components/kiosk/icons";
import { SERVER_DOWN, S, detectLanguage, roomLabel } from "../../components/kiosk/i18n";
import { useVoice } from "../../components/kiosk/useVoice";
import { PRESS_SPRING, SOFT_SPRING, stageVariants } from "../../components/kiosk/motion";
import { getPatientToken as getPatientTokenNow, getKioskSessionId, setKioskSessionId, setPatientName, setPatientToken, usePatientName, usePatientToken } from "../../lib/auth";
import { api, ApiError, LANGUAGES, SAFETY_COPY, type Language, type Sample, type Session, type UtteranceSource } from "../../lib/api";
import { canListen, startAlarm } from "../../lib/speech";
import { useStatus } from "../../lib/useStatus";

const INTERACTIVE = new Set(["consent", "name", "complaint", "followups", "readback", "teachback"]);
const WAITING = new Set(["token", "civic", "waiting", "consult"]);
const YES: Record<Language, string> = { ta: "சரி", hi: "हाँ", en: "yes" };
const NO: Record<Language, string> = { ta: "இல்லை", hi: "नहीं", en: "no" };

const SAMPLE_ALIASES: Record<string, (s: Sample) => boolean> = {
  paati: (s) => /paati/i.test(s.id + s.label),
  toothache_hi: (s) => /tooth/i.test(s.id + s.label),
  chestpain_ta: (s) => /chest/i.test(s.id + s.label),
};

export default function Kiosk() {
  const [params, setParams] = useSearchParams();
  const status = useStatus();
  const [session, setSession] = useState<Session | null>(null);
  const [turn, setTurn] = useState(0);
  const [samples, setSamples] = useState<Sample[]>([]);
  const [demo, setDemo] = useState<string | null>(null); // label of running sample
  const [demoLine, setDemoLine] = useState("");
  const [civic, setCivic] = useState<null | "eligibility" | "feedback">(null);
  const [error, setError] = useState<string | null>(null);
  const [alarmOn, setAlarmOn] = useState(false);
  const [traceOpen, setTraceOpen] = useState(false);
  const patientToken = usePatientToken();
  const patientName = usePatientName();
  const hasSampleLink = !!params.get("sample");
  const [loginDone, setLoginDone] = useState(() => !!patientToken || hasSampleLink);
  // A stored session id (this tab) means "resume where the patient was", never a blank page.
  const [resuming, setResuming] = useState(() => !hasSampleLink && !!getKioskSessionId());
  const uiLang: Language = session?.language ?? "en";
  const voice = useVoice(uiLang);
  const sessionRef = useRef<Session | null>(null);
  const demoQueue = useRef<string[]>([]);
  const spoken = useRef<string>("");
  const alarmStop = useRef<(() => void) | null>(null);
  sessionRef.current = session;

  const noMic = !canListen();

  useEffect(() => {
    api.getSamples().then(setSamples, () => undefined);
  }, []);

  useEffect(() => {
    const id = getKioskSessionId();
    if (!resuming || !id) {
      setResuming(false);
      return;
    }
    let live = true;
    api.getSession(id).then(
      (s) => {
        if (!live) return;
        setSession(s);
        setTurn((t) => t + 1);
        setLoginDone(true);
        setResuming(false);
      },
      (e: unknown) => {
        if (!live) return;
        // Session is gone (404): forget it. Network error: keep the id so a reload can retry.
        if (e instanceof ApiError && e.status === 404) setKioskSessionId(null);
        setResuming(false);
      },
    );
    return () => {
      live = false;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  useEffect(() => {
    if (session?.id) setKioskSessionId(session.id);
  }, [session?.id]);

  // While in the emergency stage, poll the session every 2 s so "Stay where you are" turns into
  // "Go to Counter n" the moment a counter frees. Paused while the tab is hidden.
  const [pollOk, setPollOk] = useState(true);
  const emergencyId = session?.stage === "emergency" ? session.id : null;
  useEffect(() => {
    if (!emergencyId) return;
    let live = true;
    const tick = () => {
      if (document.hidden) return;
      api.getSession(emergencyId).then(
        (s) => {
          if (!live) return;
          setPollOk(true);
          setSession((cur) =>
            cur && cur.id === s.id && cur.stage === s.stage && cur.emergency_counter === s.emergency_counter && cur.emergency_wait_position === s.emergency_wait_position ? cur : s,
          );
        },
        () => live && setPollOk(false),
      );
    };
    const timer = window.setInterval(tick, 2000);
    const onVisible = () => {
      if (!document.hidden) tick();
    };
    document.addEventListener("visibilitychange", onVisible);
    return () => {
      live = false;
      window.clearInterval(timer);
      document.removeEventListener("visibilitychange", onVisible);
    };
  }, [emergencyId]);

  const applySession = useCallback((s: Session) => {
    setSession(s);
    setTurn((t) => t + 1);
  }, []);

  const begin = useCallback(
    async (language: Language, sample?: Sample) => {
      setError(null);
      if (!sample && !getPatientTokenNow()) {
        // Real visits need a mobile sign-in; only the scripted demos run without one.
        setLoginDone(false);
        return;
      }
      voice.halt();
      voice.setCaption("");
      voice.setNotice(null);
      spoken.current = "";
      demoQueue.current = sample ? [...sample.utterances] : [];
      setDemo(sample ? sample.label : null);
      setCivic(null);
      try {
        applySession(await api.createSession(language, "kiosk", !!sample));
      } catch (e) {
        setDemo(null);
        if (e instanceof ApiError && e.code === "patient_login_required") {
          setLoginDone(false);
          return;
        }
        setError(SERVER_DOWN[language]);
      }
    },
    [applySession, voice],
  );

  const restart = useCallback(() => {
    voice.halt();
    alarmStop.current?.();
    setAlarmOn(false);
    demoQueue.current = [];
    setDemo(null);
    setDemoLine("");
    setSession(null);
    setKioskSessionId(null);
    setLoginDone(!!getPatientTokenNow());
    setCivic(null);
    voice.setCaption("");
    voice.setNotice(null);
    setParams({}, { replace: true });
  }, [voice, setParams]);

  const logout = useCallback(() => {
    api.patientLogout().catch(() => undefined);
    setPatientToken(null);
    setPatientName(null);
    setLoginDone(false);
  }, []);

  const startSample = useCallback(
    (sample: Sample) => void begin(sample.language, sample),
    [begin],
  );

  // Deep link: /kiosk?sample=paati|toothache_hi|chestpain_ta
  const deepLinked = useRef(false);
  useEffect(() => {
    const key = params.get("sample");
    if (!key || deepLinked.current || session || !samples.length) return;
    const match = samples.find((s) => s.id === key) ?? samples.find(SAMPLE_ALIASES[key] ?? (() => false));
    if (match) {
      deepLinked.current = true;
      startSample(match);
    }
  }, [params, samples, session, startSample]);

  const submit = useCallback(
    async (text: string, source: UtteranceSource, audio?: Blob) => {
      const s = sessionRef.current;
      if (!s || !text.trim()) return;
      voice.setState("processing");
      voice.setCaption(text);
      voice.setNotice(null);
      try {
        const res = await api.sendUtterance(s.id, text, source);
        // Evidence clip: index of this answer in transcript_native after the response.
        if (audio) {
          const idx = Math.max(0, res.session.intake.transcript_native.length - 1);
          api.uploadAudio(s.id, audio, idx).catch(() => undefined);
        }
        applySession(res.session);
      } catch {
        voice.setNotice(SERVER_DOWN[s.language]);
        voice.setState("idle");
      }
    },
    [applySession, voice],
  );

  const listenAndSubmit = useCallback(
    async (autoStop: boolean) => {
      const r = await voice.listenOnce(autoStop);
      if (r) await submit(r.text, r.source, r.audio);
    },
    [voice, submit],
  );

  // Speak the prompt for every new stage/prompt, then listen (or play the demo patient's line).
  const promptKey = session
    ? `${session.id}|${session.stage}|${session.prompt.text_native}|${turn}|${session.token?.status ?? ""}|${session.teachback?.attempts ?? ""}`
    : "";
  useEffect(() => {
    const s = sessionRef.current;
    if (!s || civic) return;
    let live = true;
    const lang = s.language;
    (async () => {
      const interactive = INTERACTIVE.has(s.stage);
      if (!interactive && spoken.current === promptKey) return;
      if (s.stage === "emergency") {
        demoQueue.current = [];
        setAlarmOn(true);
        alarmStop.current?.();
        alarmStop.current = startAlarm();
        await new Promise((r) => setTimeout(r, 3500));
        alarmStop.current?.();
        alarmStop.current = null;
        if (!live) return;
        setAlarmOn(false);
      }
      if (s.stage === "teachback" && s.teachback && !s.teachback.passed && s.teachback.attempts > 0 && s.instructions_native) {
        if (!(await voice.say(S.tbRetry[lang]))) return;
        if (!(await voice.say(s.instructions_native, { rate: 0.8 }))) return;
      }
      if (s.token?.status === "called" && WAITING.has(s.stage)) {
        spoken.current = promptKey;
        await voice.say(`${S.yourTurn[lang]}. ${roomLabel(s.token.room, lang)}`);
        return;
      }
      if (!(await voice.say(s.prompt.text_native))) return;
      if (!live) return;
      if (!interactive) {
        spoken.current = promptKey;
        return;
      }
      const next = demoQueue.current.shift();
      if (next !== undefined) {
        setDemoLine(next);
        await new Promise((r) => setTimeout(r, 600));
        if (!(await voice.say(next))) return;
        setDemoLine("");
        await submit(next, "sample");
        return;
      }
      if (s.stage === "teachback" && s.teachback?.passed) return;
      if (!noMic && s.prompt.expects !== "none") await listenAndSubmit(true);
    })();
    return () => {
      live = false;
      voice.halt();
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [promptKey, civic]);

  // Poll while waiting (token called, doctor submits the plan): one request at a time, at most
  // one every 3 s, paused while the tab is hidden and refreshed once when it becomes visible.
  const sessionId = session?.id;
  const waitingStage = !!session && WAITING.has(session.stage);
  useEffect(() => {
    if (!sessionId || !waitingStage) return;
    let live = true;
    let inflight = false;
    let timer: number | undefined;
    const tick = async () => {
      if (!live || inflight || document.hidden) return;
      inflight = true;
      try {
        const s = await api.getSession(sessionId);
        const cur = sessionRef.current;
        if (live && cur && (s.stage !== cur.stage || s.token?.status !== cur.token?.status || s.updated_at !== cur.updated_at)) {
          setSession(s);
          setTurn((t) => t + 1);
        }
      } catch {
        /* keep the last known state */
      } finally {
        inflight = false;
      }
    };
    const start = () => {
      window.clearInterval(timer);
      timer = window.setInterval(() => void tick(), 3000);
    };
    const onVisibility = () => {
      if (document.hidden) window.clearInterval(timer);
      else {
        void tick();
        start();
      }
    };
    if (!document.hidden) start();
    document.addEventListener("visibilitychange", onVisibility);
    return () => {
      live = false;
      window.clearInterval(timer);
      document.removeEventListener("visibilitychange", onVisibility);
    };
  }, [sessionId, waitingStage]);

  useEffect(
    () => () => {
      alarmStop.current?.();
    },
    [],
  );

  const muteAlarm = () => {
    alarmStop.current?.();
    alarmStop.current = null;
    setAlarmOn(false);
  };

  const sayLanguageChoice = async () => {
    const r = await voice.listenOnce(true, "en");
    const l = r ? detectLanguage(r.text) : null;
    if (l) void begin(l);
    else if (r) voice.setNotice("Please say Tamil, Hindi or English, or tap a tile.");
  };

  // ------------------------------------------------------------------------ render
  const lang = uiLang;
  const stage = session?.stage;
  const demoRunning = demo !== null && (demoQueue.current.length > 0 || demoLine !== "");
  const paati = samples.find((s) => s.id === "paati") ?? samples.find(SAMPLE_ALIASES.paati);
  const otherSamples = samples.filter((s) => s !== paati);

  let body: ReactNode;
  if (!session && resuming) {
    body = <p role="status" className="py-16 text-2xl text-muted">{S.pleaseWait.en}</p>;
  } else if (!session && !loginDone) {
    body = <PatientLogin voice={voice} noMic={noMic} onDone={() => setLoginDone(true)} />;
  } else if (!session) {
    body = (
      <StartScreen
        patientName={patientToken ? patientName : null}
        onLogout={logout}
        voice={voice}
        error={error}
        noMic={noMic}
        paati={paati}
        others={otherSamples}
        onLang={(l) => void begin(l)}
        onSample={startSample}
        onSay={sayLanguageChoice}
        sttBrowser={status.state === "ready" ? status.status.providers.stt === "browser" : true}
      />
    );
  } else if (stage === "emergency") {
    body = <EmergencyScreen session={session} alarmOn={alarmOn} onMute={muteAlarm} onRestart={restart} pollOk={pollOk} />;
  } else if (civic === "eligibility") {
    body = <EligibilityFlow session={session} voice={voice} onClose={() => setCivic(null)} />;
  } else if (civic === "feedback") {
    body = <FeedbackFlow session={session} voice={voice} onClose={() => setCivic(null)} />;
  } else if (stage && WAITING.has(stage)) {
    body = (
      <>
      <TokenScreen session={session}>
        {stage !== "consult" && <CivicOffers lang={lang} onPick={setCivic} />}
        {stage === "consult" && (
          <p lang={lang} className="text-2xl font-semibold">
            {S.inConsult[lang]}
          </p>
        )}
      </TokenScreen>
      </>
    );
  } else if (stage === "teachback") {
    body = (
      <div className="flex w-full flex-col items-center gap-6">
        <TeachbackScreen
          session={session}
          speaking={voice.state === "speaking"}
          onListen={() => void voice.say(session.instructions_native ?? session.prompt.text_native)}
          onSlow={() => void voice.say(session.instructions_native ?? session.prompt.text_native, { rate: 0.75 })}
        />
        <TeachbackBanner session={session} />
        {!session.teachback?.passed && (
          <>
            <PromptCard session={session} onReplay={() => void voice.say(session.prompt.text_native)} speaking={voice.state === "speaking"} />
            {Controls()}
          </>
        )}
      </div>
    );
  } else if (stage === "done") {
    body = (
      <div className="flex w-full flex-col items-center gap-6 text-center">
        <TeachbackBanner session={session} />
        <motion.div
          className="grid size-28 place-items-center rounded-full bg-emerald-100 text-emerald-800"
          initial={{ scale: 0.6, opacity: 0 }}
          animate={{ scale: 1, opacity: 1 }}
          transition={SOFT_SPRING}
        >
          <DrawCheck className="size-16" strokeWidth={3} delay={0.25} />
        </motion.div>
        <p lang={lang} className="text-4xl font-bold leading-snug">
          {S.thankYou[lang]}
        </p>
        {lang !== "en" && <p className="text-lg text-muted">{S.thankYou.en}</p>}
        <BigButton tone="neutral" onClick={restart}>
          <Bi text={S.newPatient} lang={lang} />
        </BigButton>
      </div>
    );
  } else {
    body = (
      <div className="flex w-full flex-col items-center gap-6">
        <PromptCard session={session} onReplay={() => void voice.say(session.prompt.text_native)} speaking={voice.state === "speaking"} />
        {stage === "readback" && <ReadbackCard session={session} />}
        {Controls()}
      </div>
    );
  }

  const stageKey = civic ? `civic-${civic}` : !session ? (resuming ? "resume" : loginDone ? "start" : "login") : stage === "emergency" ? "emergency" : stage && WAITING.has(stage) ? "token" : (stage ?? "start");
  const progressStage = !session || civic || !stage || stage === "emergency" || stage === "teachback" || stage === "done" ? null : WAITING.has(stage) ? "token" : stage;

  function Controls() {
    if (!session) return null;
    const s = session;
    const L = s.language;
    const expects = s.prompt.expects;
    const busy = voice.state === "processing";
    if (demoRunning) {
      return (
        <div className="w-full max-w-2xl rounded-3xl border-2 border-dashed border-brand-600 bg-white px-6 py-5 text-center">
          <p className="text-base font-semibold text-brand-700">{S.sampleSays.en} · {demo}</p>
          <p lang={L} className="mt-1 min-h-10 text-3xl font-semibold">
            {demoLine || voice.caption}
          </p>
        </div>
      );
    }
    const hold = (
      <HoldToTalk
        lang={L}
        state={voice.state}
        level={voice.level}
        caption={voice.caption}
        notice={voice.notice}
        compact={expects === "yes_no" || expects === "choice"}
        micDisabled={noMic}
        typeOpen={noMic}
        onStart={() => void listenAndSubmit(false)}
        onStop={voice.stop}
        onType={(t) => void submit(t, "typed")}
      />
    );
    return (
      <>
        {expects === "yes_no" && (
          <YesNoButtons
            lang={L}
            variant={s.stage === "readback" ? "confirm" : "yesno"}
            disabled={busy}
            onYes={() => void submit(YES[L], "typed")}
            onNo={() => void submit(NO[L], "typed")}
          />
        )}
        {expects === "choice" && s.prompt.choices && (
          <ChoiceButtons choices={s.prompt.choices} disabled={busy} onPick={(c) => void submit(c, "typed")} />
        )}
        {hold}
      </>
    );
  }

  return (
    <MotionConfig reducedMotion="user">
    <div data-kiosk className="flex min-h-dvh flex-col bg-gradient-to-b from-brand-50 via-white to-white">
      <KioskStyles />
      <header className="sticky top-0 z-30 border-b-2 border-line bg-white/95 backdrop-blur">
        <div className="mx-auto flex max-w-3xl items-center gap-3 px-4 py-3">
          <Link to="/" className="flex items-center gap-2 text-xl font-bold text-brand-700 no-underline">
            <img src="/favicon.svg" alt="" className="size-8" />
            OPD Setu
          </Link>
          <span className="flex-1" />
          {session && (
            <>
              <span lang={lang} className="rounded-full bg-brand-100 px-3 py-1 text-lg font-semibold text-brand-800">
                {LANGUAGES[lang].label}
              </span>
              <button type="button" onClick={restart} className="min-h-12 rounded-xl border-2 border-slate-500 bg-white px-4 py-2 text-lg font-semibold hover:bg-slate-50">
                {demo ? S.stopDemo.en : S.startOver.en}
              </button>
            </>
          )}
        </div>
      </header>
      <main className="mx-auto flex w-full max-w-3xl flex-1 flex-col items-center gap-6 overflow-x-clip px-4 py-6 sm:py-8 lg:max-w-4xl">
        <AnimatePresence initial={false}>
          {progressStage && (
            <motion.div key="progress" className="flex w-full justify-center" initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }} transition={{ duration: 0.3 }}>
              <StageProgress stage={progressStage} lang={lang} />
            </motion.div>
          )}
        </AnimatePresence>
        <AnimatePresence mode="wait" initial={false} custom={stageKey === "emergency"}>
          <motion.div
            key={stageKey}
            custom={stageKey === "emergency"}
            variants={stageVariants}
            initial="enter"
            animate="center"
            exit="exit"
            className="flex w-full flex-col items-center"
          >
            {body}
          </motion.div>
        </AnimatePresence>
      </main>
      <footer className="border-t-2 border-line bg-surface">
        <div className="mx-auto max-w-3xl px-4 py-3">
          <p className="text-center text-sm text-muted">{SAFETY_COPY}</p>
          <details className="mt-2" onToggle={(e) => setTraceOpen((e.currentTarget as HTMLDetailsElement).open)}>
            <summary className="flex cursor-pointer items-center gap-2 text-base font-semibold text-brand-800">
              <TraceIcon className="size-5" /> How the agents decided
              <ChevronIcon className="size-4" />
            </summary>
            {traceOpen && (
              <div className="mt-3">
                <TracePanel sessionId={session?.id ?? "none"} maxHeight="22rem" key={`${session?.id}-${turn}`} />
              </div>
            )}
          </details>
        </div>
      </footer>
    </div>
    </MotionConfig>
  );
}

function StartScreen({
  patientName,
  onLogout,
  voice,
  error,
  noMic,
  paati,
  others,
  onLang,
  onSample,
  onSay,
  sttBrowser,
}: {
  patientName: string | null;
  onLogout: () => void;
  voice: ReturnType<typeof useVoice>;
  error: string | null;
  noMic: boolean;
  paati?: Sample;
  others: Sample[];
  onLang: (l: Language) => void;
  onSample: (s: Sample) => void;
  onSay: () => void;
  sttBrowser: boolean;
}) {
  const tiles: Language[] = ["ta", "hi", "en"];
  return (
    <div className="flex w-full flex-col items-center gap-6">
      {patientName && (
        <div className="flex w-full flex-wrap items-center justify-center gap-3 rounded-3xl border-2 border-brand-600 bg-brand-50 px-5 py-4">
          <p className="text-2xl font-bold text-brand-800">
            <span lang="ta">{S.welcomeBack.ta}</span> · <span lang="hi">{S.welcomeBack.hi}</span> · {S.welcomeBack.en}, {patientName}
          </p>
          <Link to="/my-visits" className="inline-flex min-h-14 items-center rounded-2xl bg-brand-700 px-5 py-2 text-xl font-bold text-white no-underline hover:bg-brand-600">
            {S.myVisits.en}
          </Link>
          <button type="button" onClick={onLogout} className="min-h-14 rounded-2xl border-2 border-slate-500 bg-white px-5 py-2 text-xl font-semibold hover:bg-slate-50">
            {S.logout.en}
          </button>
        </div>
      )}
      <div className="text-center">
        <p className="text-3xl font-bold text-brand-800 sm:text-5xl">வணக்கம் · नमस्ते · Welcome</p>
        <p className="mt-3 text-xl text-muted sm:text-2xl">
          <span lang="ta">உங்கள் மொழியைத் தேர்ந்தெடுக்கவும்</span> · <span lang="hi">अपनी भाषा चुनें</span> · Choose your language
        </p>
      </div>
      <div className="grid w-full gap-4 sm:grid-cols-3">
        {tiles.map((l, n) => (
          <motion.button
            key={l}
            type="button"
            onClick={() => onLang(l)}
            initial={{ opacity: 0, y: 14 }}
            animate={{ opacity: 1, y: 0 }}
            whileTap={{ scale: 0.97 }}
            transition={{ ...PRESS_SPRING, opacity: { duration: 0.4, delay: 0.1 + n * 0.08 }, y: { duration: 0.45, delay: 0.1 + n * 0.08, ease: [0.22, 1, 0.36, 1] } }}
            className="flex min-h-28 flex-col items-center justify-center gap-0 rounded-[2rem] border-4 border-brand-700 bg-white p-5 shadow-lg transition-colors hover:bg-brand-50 sm:min-h-44"
          >
            <span lang={l} className="text-5xl font-black text-brand-800 sm:text-6xl">
              {LANGUAGES[l].label}
            </span>
            <span className="text-xl text-muted">{LANGUAGES[l].english}</span>
          </motion.button>
        ))}
      </div>
      {!noMic && (
        <button
          type="button"
          onClick={onSay}
          disabled={voice.state === "listening"}
          className="inline-flex min-h-16 items-center gap-3 rounded-full border-2 border-brand-600 bg-white px-7 py-3 text-xl font-semibold text-brand-700 hover:bg-brand-50"
        >
          <MicIcon className={`size-7 ${voice.state === "listening" ? "animate-pulse text-amber-600" : ""}`} />
          {voice.state === "listening" ? "Listening… தமிழ் / हिन्दी / English" : "Or say your language"}
        </button>
      )}
      {voice.caption && <p className="text-xl text-muted">{voice.caption}</p>}
      {voice.notice && <div role="alert" className="w-full rounded-2xl border-2 border-amber-500 bg-amber-50 px-5 py-3 text-lg text-amber-900">{voice.notice}</div>}
      {error && <p role="alert" className="w-full rounded-2xl border-2 border-red-700 bg-red-50 px-5 py-3 text-lg text-red-800">{error}</p>}
      {noMic && (
        <p className="rounded-2xl bg-amber-50 px-5 py-3 text-center text-lg text-amber-900">
          This browser cannot listen. You can type your answers, or try a demo patient below. Chrome on http://localhost gives the full voice experience.
        </p>
      )}
      {sttBrowser && !noMic && <p className="text-center text-sm text-muted">Voice runs in your browser (Chrome, needs internet). No API keys needed.</p>}

      <section className="w-full rounded-3xl border-2 border-dashed border-line bg-surface p-5">
        <h2 className="mb-1 text-lg font-bold text-muted">Demo visit (no login, scripted)</h2>
        <p className="mb-3 text-base text-muted">A scripted patient speaks every answer by itself, so the whole flow runs without a microphone. Demo visits are not saved to any patient's record.</p>
        <div className="flex flex-wrap gap-3">
          {paati && (
            <button type="button" onClick={() => onSample(paati)} className="inline-flex min-h-16 items-center gap-2 rounded-2xl bg-brand-700 px-6 py-4 text-xl font-bold text-white shadow hover:bg-brand-600">
              <PlayIcon className="size-6" /> Try Paati's visit
            </button>
          )}
          {others.map((s) => (
            <button key={s.id} type="button" onClick={() => onSample(s)} className="inline-flex min-h-16 items-center gap-2 rounded-2xl border-2 border-brand-600 bg-white px-5 py-4 text-lg font-semibold text-brand-800 hover:bg-brand-50">
              <PlayIcon className="size-5" /> {s.label}
            </button>
          ))}
        </div>
      </section>
    </div>
  );
}

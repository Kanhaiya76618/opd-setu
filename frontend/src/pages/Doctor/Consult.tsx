import { AnimatePresence, motion } from "motion/react";
import { useRef, useState } from "react";
import { api, isKeyNotSet, LANGUAGES, type Language } from "../../lib/api";
import { MicIcon } from "../../components/Icons";
import { VolumeIcon } from "../../components/staff/icons";
import { listenOnce, speakText } from "../../components/staff/speech";
import { SPRING } from "../../components/staff/motion";
import { btnGhost, btnPrimary, Card } from "../../components/staff/ui";
import { PHRASES } from "./phrases";

interface Line {
  who: "patient" | "doctor";
  native: string;
  en: string;
}

/** Two-pane consult captions: patient (native + English) and doctor (English -> spoken in patient's language). */
export default function Consult({ sessionId, lang }: { sessionId: string; lang: Language }) {
  const [lines, setLines] = useState<Line[]>([]);
  const [keyMissing, setKeyMissing] = useState(false);
  const [busy, setBusy] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [patientDraft, setPatientDraft] = useState("");
  const [doctorDraft, setDoctorDraft] = useState("");
  const [listening, setListening] = useState<"patient" | "doctor" | null>(null);
  const endRef = useRef<HTMLDivElement>(null);
  const langName = LANGUAGES[lang].english;

  const push = (l: Line) => {
    setLines((prev) => [...prev, l]);
    window.setTimeout(() => endRef.current?.scrollIntoView({ behavior: "smooth" }), 50);
  };

  const translate = async (text: string, from: Language, to: Language): Promise<string | null> => {
    if (from === to) return text;
    try {
      const r = await api.interpret(sessionId, text, from, to);
      setKeyMissing(false);
      return r.text;
    } catch (e) {
      if (isKeyNotSet(e)) {
        setKeyMissing(true);
        return null;
      }
      setError(e instanceof Error ? e.message : "Translation failed");
      return null;
    }
  };

  const patientSaid = async (text: string) => {
    if (!text.trim()) return;
    setError(null);
    setBusy("Translating…");
    const en = await translate(text.trim(), lang, "en");
    setBusy(null);
    push({ who: "patient", native: text.trim(), en: en ?? "(translation key not set)" });
    setPatientDraft("");
  };

  const doctorSays = async (text: string) => {
    if (!text.trim()) return;
    setError(null);
    setBusy("Translating…");
    const native = await translate(text.trim(), "en", lang);
    setBusy(null);
    if (native == null) return;
    push({ who: "doctor", native, en: text.trim() });
    setDoctorDraft("");
    setBusy("Speaking…");
    await speakText(native, lang);
    setBusy(null);
  };

  const template = async (i: number) => {
    const p = PHRASES[i]!;
    push({ who: "doctor", native: p[lang], en: p.en });
    setBusy("Speaking…");
    await speakText(p[lang], lang);
    setBusy(null);
  };

  const dictate = async (who: "patient" | "doctor") => {
    setError(null);
    setListening(who);
    try {
      const text = await listenOnce(who === "patient" ? lang : "en");
      if (who === "patient") await patientSaid(text);
      else setDoctorDraft(text);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Could not listen");
    } finally {
      setListening(null);
    }
  };

  return (
    <div className="space-y-4">
      {keyMissing && (
        <div role="alert" className="rounded-xl border-2 border-amber-500 bg-amber-50 px-4 py-3 text-amber-900">
          <p className="font-bold">Translation key not set</p>
          <p className="text-sm">
            Free-form interpretation needs a Sarvam, Gemini or OpenAI key in <code>.env</code>. You can still tap a template
            phrase below; it is spoken to the patient in {langName}.
          </p>
        </div>
      )}
      {error && <p role="alert" className="text-sm text-danger-700">{error}</p>}

      <div className="grid items-start gap-4 xl:grid-cols-[minmax(0,1.15fr)_minmax(0,1fr)]">
        <div className="space-y-4">
      <Card title="Captions" right={busy && <span className="text-xs text-muted">{busy}</span>}>
        <div className="grid max-h-[30rem] min-h-[18rem] gap-2 overflow-y-auto">
          {lines.length === 0 && <p className="py-8 text-center text-sm text-muted">Conversation will appear here. Add what the patient said, or speak as the doctor.</p>}
          <AnimatePresence initial={false}>
          {lines.map((l, i) => (
            <motion.div
              key={i}
              layout
              initial={{ opacity: 0, y: 14, x: l.who === "patient" ? -16 : 16, scale: 0.96 }}
              animate={{ opacity: 1, y: 0, x: 0, scale: 1 }}
              transition={SPRING}
              className={`max-w-[88%] rounded-xl px-3 py-2 ${l.who === "patient" ? "bg-sky-50" : "ml-auto bg-brand-50"}`}
            >
              <p className="text-xs font-semibold uppercase text-muted">{l.who}</p>
              <p lang={lang} className="text-lg leading-snug">{l.native}</p>
              {l.native !== l.en && <p className="text-sm text-slate-600">{l.en}</p>}
            </motion.div>
          ))}
          </AnimatePresence>
          <div ref={endRef} />
        </div>
      </Card>

      <Card title={`Common phrases (spoken in ${langName})`}>
        <div className="grid grid-cols-1 gap-2 sm:grid-cols-2">
          {PHRASES.map((p, i) => (
            <button
              key={p.en}
              type="button"
              onClick={() => void template(i)}
              className="flex items-start gap-2 rounded-lg border border-line bg-white px-3 py-2 text-left transition-colors hover:border-brand-600 hover:bg-brand-50 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-brand-600 active:scale-[0.98]"
            >
              <VolumeIcon className="mt-0.5 size-4 shrink-0 text-brand-700" />
              <span>
                <span className="block text-sm font-semibold">{p.en}</span>
                {lang !== "en" && <span lang={lang} className="block text-sm text-muted">{p[lang]}</span>}
              </span>
            </button>
          ))}
        </div>
      </Card>
        </div>
      <div className="space-y-4">
        <Card title={`Patient (${langName})`}>
          <div className="space-y-2">
            <div className="flex gap-2">
              <input
                lang={lang}
                value={patientDraft}
                onChange={(e) => setPatientDraft(e.target.value)}
                onKeyDown={(e) => e.key === "Enter" && void patientSaid(patientDraft)}
                placeholder={`Patient's words in ${langName}`}
                className="min-w-0 flex-1 rounded-lg border border-line px-3 py-2"
              />
              <button type="button" className={btnGhost} onClick={() => void dictate("patient")} disabled={listening !== null}>
                <MicIcon className="size-4" />
                {listening === "patient" ? "Listening…" : "Listen"}
              </button>
              <button type="button" className={btnPrimary} onClick={() => void patientSaid(patientDraft)}>
                Add
              </button>
            </div>
          </div>
        </Card>
        <Card title="Doctor (English)">
          <div className="flex gap-2">
            <input
              value={doctorDraft}
              onChange={(e) => setDoctorDraft(e.target.value)}
              onKeyDown={(e) => e.key === "Enter" && void doctorSays(doctorDraft)}
              placeholder={`Type in English; spoken in ${langName}`}
              className="min-w-0 flex-1 rounded-lg border border-line px-3 py-2"
            />
            <button type="button" className={btnGhost} onClick={() => void dictate("doctor")} disabled={listening !== null}>
              <MicIcon className="size-4" />
              {listening === "doctor" ? "Listening…" : "Dictate"}
            </button>
            <button type="button" className={btnPrimary} onClick={() => void doctorSays(doctorDraft)}>
              <VolumeIcon className="size-4" /> Speak
            </button>
          </div>
        </Card>
      </div>

      </div>
    </div>
  );
}

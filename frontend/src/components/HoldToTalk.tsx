// Huge accessible hold-to-talk button for the kiosk (pointer + keyboard).
//
// Press and hold to speak, release to send. A quick tap latches: it keeps listening until the
// next tap. While the kiosk is already listening hands-free, a tap finishes the answer.
// Includes a level ring, a live caption area and a tap-to-type fallback.

import { useEffect, useRef, useState, type FormEvent, type KeyboardEvent, type ReactNode } from "react";
import { AnimatePresence, motion, useMotionValue, useReducedMotion, useSpring, useTransform } from "motion/react";
import type { Language } from "../lib/api";
import { CheckIcon, KeyboardIcon, MicIcon } from "./kiosk/icons";
import { S } from "./kiosk/i18n";
import { PRESS_SPRING } from "./kiosk/motion";

export type MicState = "idle" | "listening" | "processing" | "speaking";

interface HoldToTalkProps {
  lang: Language;
  state: MicState;
  /** Microphone level 0..1 for the ring. */
  level: number;
  /** Live caption (interim transcript) or the last thing heard. */
  caption: string;
  onStart: () => void;
  onStop: () => void;
  onType: (text: string) => void;
  /** Friendly error / hint, already localised. */
  notice?: ReactNode;
  /** Open the typing box immediately (no microphone support). */
  typeOpen?: boolean;
  /** Smaller button for screens that also show other content. */
  compact?: boolean;
  /** Hide the mic and show only typing (no mic at all). */
  micDisabled?: boolean;
  placeholder?: string;
}

const HOLD_MS = 450;
const WAVE = [0.5, 0.85, 1, 0.7, 0.45];

/** Speaking: five soft bars that rise and fall (static heights under reduced motion). */
function Waveform({ reduce, compact }: { reduce: boolean; compact: boolean }) {
  const h = compact ? 40 : 56;
  return (
    <span className="flex items-center gap-1.5" aria-hidden="true" style={{ height: h }}>
      {WAVE.map((v, i) => (
        <motion.span
          key={i}
          className="w-2.5 rounded-full bg-white"
          style={{ height: h, scaleY: reduce ? v : undefined }}
          initial={reduce ? false : { scaleY: v * 0.5 }}
          animate={reduce ? undefined : { scaleY: [v * 0.45, v, v * 0.6, 1, v * 0.45] }}
          transition={{ duration: 1.8 + i * 0.18, repeat: Infinity, ease: "easeInOut" }}
        />
      ))}
    </span>
  );
}

export default function HoldToTalk({
  lang,
  state,
  level,
  caption,
  onStart,
  onStop,
  onType,
  notice,
  typeOpen = false,
  compact = false,
  micDisabled = false,
  placeholder,
}: HoldToTalkProps) {
  const [typing, setTyping] = useState(typeOpen);
  const [text, setText] = useState("");
  const downAt = useRef<number | null>(null);
  const pressActive = useRef(false);
  const ignoreUp = useRef(false);
  const stateRef = useRef(state);
  const inputRef = useRef<HTMLInputElement>(null);
  const reduce = !!useReducedMotion();
  // Mic level drives the ring through a motion value (no React re-render per frame).
  const levelMv = useMotionValue(0);
  const levelSmooth = useSpring(levelMv, { stiffness: 120, damping: 20, mass: 0.6 });
  const levelScale = useTransform(levelSmooth, [0, 1], [1.08, 1.65]);
  const levelOpacity = useTransform(levelSmooth, [0, 1], [0.5, 1]);
  useEffect(() => {
    levelMv.set(Math.max(0, Math.min(1, level)));
  }, [level, levelMv]);

  useEffect(() => {
    stateRef.current = state;
  }, [state]);
  useEffect(() => {
    if (typeOpen) setTyping(true);
  }, [typeOpen]);
  useEffect(() => {
    if (typing) inputRef.current?.focus();
  }, [typing]);

  const press = () => {
    if (pressActive.current || micDisabled) return;
    pressActive.current = true;
    if (stateRef.current === "listening") {
      ignoreUp.current = true;
      onStop();
      return;
    }
    if (stateRef.current !== "idle") {
      ignoreUp.current = true;
      return;
    }
    ignoreUp.current = false;
    downAt.current = performance.now();
    onStart();
  };
  const release = () => {
    if (!pressActive.current) return;
    pressActive.current = false;
    if (ignoreUp.current) {
      ignoreUp.current = false;
      return;
    }
    const held = performance.now() - (downAt.current ?? 0);
    if (held >= HOLD_MS) onStop(); // hold-to-talk; a quick tap latches until the next tap
  };

  const onKeyDown = (e: KeyboardEvent<HTMLButtonElement>) => {
    if ((e.key === " " || e.key === "Enter") && !e.repeat) {
      e.preventDefault();
      press();
    }
  };
  const onKeyUp = (e: KeyboardEvent<HTMLButtonElement>) => {
    if (e.key === " " || e.key === "Enter") {
      e.preventDefault();
      release();
    }
  };

  const submitText = (e: FormEvent) => {
    e.preventDefault();
    const v = text.trim();
    if (!v) return;
    setText("");
    onType(v);
  };

  const listening = state === "listening";
  const busy = state === "processing";
  const speaking = state === "speaking";
  const size = compact ? "size-32 sm:size-36" : "size-40 sm:size-48";
  const label =
    listening ? S.listening : busy ? S.understanding : speaking ? S.speaking : S.holdToTalk;
  const tone = listening
    ? "bg-amber-700 hover:bg-amber-700"
    : busy
      ? "bg-slate-600"
      : speaking
        ? "bg-sky-800"
        : "bg-brand-700 hover:bg-brand-600";
  const halo = listening ? "bg-amber-400/40" : speaking ? "bg-sky-300/40" : "bg-brand-100";

  return (
    <div className="flex w-full flex-col items-center gap-4" data-state={state}>
      {!micDisabled && (
        <div className="flex flex-col items-center gap-3">
          <div className={`relative grid place-items-center ${size}`}>
            {/* soft halo: follows the voice while listening, breathes gently otherwise */}
            {listening ? (
              <>
                <motion.span
                  aria-hidden="true"
                  className={`absolute inset-0 rounded-full ${halo}`}
                  style={{ scale: reduce ? 1.2 : levelScale, opacity: reduce ? 1 : levelOpacity }}
                />
                {reduce ? (
                  <span aria-hidden="true" className="absolute -inset-1 rounded-full border-4 border-amber-700" />
                ) : (
                  [0, 0.9].map((d) => (
                    <motion.span
                      key={d}
                      aria-hidden="true"
                      className="absolute inset-0 rounded-full border-4 border-amber-700"
                      initial={{ scale: 1, opacity: 0.7 }}
                      animate={{ scale: 1.55, opacity: 0 }}
                      transition={{ duration: 1.8, delay: d, repeat: Infinity, ease: "easeOut" }}
                    />
                  ))
                )}
              </>
            ) : (
              <motion.span
                aria-hidden="true"
                className={`absolute inset-0 rounded-full ${halo}`}
                animate={reduce || busy ? undefined : { scale: [1, 1.07, 1], opacity: [0.85, 1, 0.85] }}
                transition={{ duration: 3.4, repeat: Infinity, ease: "easeInOut" }}
              />
            )}
            {busy && (
              <span aria-hidden="true" className="kiosk-spin absolute -inset-2 rounded-full border-[6px] border-slate-300 border-t-slate-700" />
            )}
            <motion.button
              type="button"
              whileTap={{ scale: 0.94 }}
              transition={PRESS_SPRING}
              aria-pressed={listening}
              aria-label={`${S.holdToTalk[lang]} (${S.holdToTalk.en})`}
              disabled={busy}
              onPointerDown={(e) => {
                e.currentTarget.setPointerCapture(e.pointerId);
                press();
              }}
              onPointerUp={release}
              onPointerCancel={release}
              onContextMenu={(e) => e.preventDefault()}
              onKeyDown={onKeyDown}
              onKeyUp={onKeyUp}
              style={{ touchAction: "none", WebkitTouchCallout: "none", userSelect: "none" }}
              className={`relative grid size-full place-items-center rounded-full text-white shadow-xl ring-4 ring-white outline-offset-6 transition-colors duration-200 disabled:opacity-90 ${tone}`}
            >
              {busy ? (
                <span className="flex items-end gap-1.5" aria-hidden="true">
                  {[0, 1, 2].map((i) => (
                    <motion.span
                      key={i}
                      className="size-4 rounded-full bg-white"
                      initial={{ opacity: 0.5 }}
                      animate={reduce ? { opacity: [0.4, 1, 0.4] } : { y: [0, -9, 0], opacity: [0.5, 1, 0.5] }}
                      transition={{ duration: 1.3, delay: i * 0.2, repeat: Infinity, ease: "easeInOut" }}
                    />
                  ))}
                </span>
              ) : speaking ? (
                <Waveform reduce={reduce} compact={compact} />
              ) : (
                <MicIcon className={compact ? "size-14" : "size-20"} />
              )}
            </motion.button>
          </div>
          <p className="text-center text-2xl font-bold" lang={lang} aria-live="polite">
            {label[lang]}
          </p>
          {lang !== "en" && <p className="-mt-3 text-center text-base text-muted">{label.en}</p>}
        </div>
      )}

      <div
        className="min-h-16 w-full max-w-2xl rounded-2xl border-2 border-line bg-white px-5 py-3 text-center text-2xl leading-snug"
        lang={lang}
        aria-live="polite"
        aria-label={S.youSaid.en}
      >
        {caption ? (
          <span className={listening ? "italic text-slate-600" : "font-medium"}>{caption}</span>
        ) : (
          <span className="text-slate-500">…</span>
        )}
      </div>

      <AnimatePresence initial={false}>
        {notice && (
          <motion.div
            key="notice"
            role="alert"
            initial={{ opacity: 0, y: -8 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0 }}
            transition={{ duration: 0.3 }}
            className="w-full max-w-2xl rounded-2xl border-2 border-amber-600 bg-amber-50 px-5 py-3 text-lg text-amber-900"
          >
            {notice}
          </motion.div>
        )}
      </AnimatePresence>

      {typing ? (
        <form onSubmit={submitText} className="flex w-full max-w-2xl gap-3">
          <input
            ref={inputRef}
            value={text}
            onChange={(e) => setText(e.target.value)}
            lang={lang}
            placeholder={placeholder ?? S.typePlaceholder[lang]}
            aria-label={S.typeInstead.en}
            className="min-w-0 flex-1 min-h-16 rounded-2xl border-2 border-slate-500 bg-white px-5 py-4 text-2xl focus:border-brand-700"
          />
          <button
            type="submit"
            disabled={!text.trim() || busy}
            className="inline-flex min-h-16 items-center gap-2 rounded-2xl bg-brand-700 px-6 text-xl font-semibold text-white disabled:opacity-50"
          >
            <CheckIcon className="size-6" />
            {S.send[lang]}
          </button>
        </form>
      ) : (
        <button
          type="button"
          onClick={() => setTyping(true)}
          className="inline-flex min-h-16 items-center gap-2 rounded-2xl border-2 border-line bg-white px-6 py-3 text-xl font-medium text-brand-800 transition-colors hover:bg-brand-50"
        >
          <KeyboardIcon className="size-6" />
          {S.typeInstead[lang]}
          {lang !== "en" && <span className="text-base text-muted"> · {S.typeInstead.en}</span>}
        </button>
      )}
    </div>
  );
}

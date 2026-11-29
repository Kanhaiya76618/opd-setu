// Shared voice state for the kiosk: mic state, level ring, live caption, friendly errors, and
// abortable speak/listen helpers. Used by the main flow and by the civic mini-flows.

import { useCallback, useEffect, useRef, useState, type ReactNode } from "react";
import type { Language } from "../../lib/api";
import { ListenError, speak, startListening, stopSpeech, type Listener, type ListenResult } from "../../lib/speech";
import type { MicState } from "../HoldToTalk";
import { LISTEN_ERRORS } from "./i18n";

export interface Voice {
  state: MicState;
  level: number;
  caption: string;
  notice: ReactNode;
  setState: (s: MicState) => void;
  setCaption: (c: string) => void;
  setNotice: (n: ReactNode) => void;
  /** Speak and resolve true when finished, false if interrupted. */
  say: (text: string, opts?: { rate?: number; lang?: Language }) => Promise<boolean>;
  /** Listen once. Resolves null (with a friendly notice) on silence, denial or errors. */
  listenOnce: (autoStop: boolean, lang?: Language) => Promise<ListenResult | null>;
  stop: () => void;
  /** Interrupt speaking and listening. */
  halt: () => void;
}

export function friendlyNotice(code: keyof typeof LISTEN_ERRORS, lang: Language): ReactNode {
  const m = LISTEN_ERRORS[code];
  return (
    <>
      <span lang={lang}>{m[lang]}</span>
      {lang !== "en" && <span className="mt-1 block text-base text-amber-800">{m.en}</span>}
    </>
  );
}

export function useVoice(uiLang: Language): Voice {
  const [state, setState] = useState<MicState>("idle");
  const [level, setLevel] = useState(0);
  const [caption, setCaption] = useState("");
  const [notice, setNotice] = useState<ReactNode>(null);
  const listener = useRef<Listener | null>(null);
  const speakCtl = useRef<AbortController | null>(null);
  const langRef = useRef(uiLang);
  langRef.current = uiLang;

  const halt = useCallback(() => {
    speakCtl.current?.abort();
    speakCtl.current = null;
    stopSpeech();
    listener.current?.cancel();
    listener.current = null;
    setLevel(0);
    // An interrupted say/listen must not leave the UI stuck on "Speaking…" / "Listening…".
    setState((s) => (s === "speaking" || s === "listening" ? "idle" : s));
  }, []);

  useEffect(() => () => halt(), [halt]);

  const say = useCallback(async (text: string, opts?: { rate?: number; lang?: Language }) => {
    speakCtl.current?.abort();
    const ctl = new AbortController();
    speakCtl.current = ctl;
    setState("speaking");
    await speak(text, opts?.lang ?? langRef.current, { rate: opts?.rate, signal: ctl.signal });
    if (speakCtl.current === ctl) {
      speakCtl.current = null;
      setState((s) => (s === "speaking" ? "idle" : s));
    }
    return !ctl.signal.aborted;
  }, []);

  const listenOnce = useCallback(async (autoStop: boolean, lang?: Language) => {
    if (listener.current) return null;
    speakCtl.current?.abort();
    stopSpeech();
    setNotice(null);
    setCaption("");
    setState("listening");
    const l = startListening(lang ?? langRef.current, {
      autoStop,
      onInterim: setCaption,
      onLevel: setLevel,
    });
    listener.current = l;
    try {
      const r = await l.done;
      return r;
    } catch (err) {
      const e = err instanceof ListenError ? err : new ListenError("failed");
      if (!(e.code === "failed" && e.message === "aborted")) setNotice(friendlyNotice(e.code, langRef.current));
      return null;
    } finally {
      if (listener.current === l) listener.current = null;
      setLevel(0);
      setState((s) => (s === "listening" ? "idle" : s));
    }
  }, []);

  const stop = useCallback(() => listener.current?.stop(), []);

  return { state, level, caption, notice, setState, setCaption, setNotice, say, listenOnce, stop, halt };
}

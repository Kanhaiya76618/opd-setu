// Speech I/O for the kiosk and consult screens (docs/ARCHITECTURE.md sections 3 and 4).
// STUB: the interface is fixed here; the speech agent implements the bodies.
//
// TODO(speech agent):
// - listen(): if `GET /api/status` says providers.stt === "sarvam", record with MediaRecorder
//   and POST /api/stt (api.stt); otherwise use the Web Speech API (webkitSpeechRecognition,
//   Chrome, needs http://localhost or HTTPS and internet) with `lang` = LANGUAGES[lang].bcp47.
// - speak(): TTS chain Sarvam -> Piper -> browser. POST /api/tts (api.tts) and play the WAV;
//   on ApiError key_not_set (503) fall back to window.speechSynthesis with a voice matching
//   the BCP 47 tag (Chrome desktop has no Tamil voice, so the server path matters for "ta").
// - Never route microphone audio to the speakers.

import type { Language } from "./api";

export interface ListenOptions {
  /** Stop listening after this much silence or total time (ms). */
  timeoutMs?: number;
  /** Partial results while the patient is still speaking (live captions). */
  onInterim?: (text: string) => void;
  signal?: AbortSignal;
}

export interface SpeakOptions {
  /** 1 = normal; teach-back re-explains slowly with e.g. 0.8. */
  rate?: number;
  signal?: AbortSignal;
}

export type SpeechEngineName = "sarvam" | "piper" | "browser";

export class SpeechNotImplementedError extends Error {
  constructor(what: string) {
    super(`speech.ts: ${what} is not implemented yet (docs/ARCHITECTURE.md section 4)`);
    this.name = "SpeechNotImplementedError";
  }
}

/** True when this browser can do speech recognition at all (server STT or Web Speech). */
export function canListen(): boolean {
  return typeof window !== "undefined" && ("SpeechRecognition" in window || "webkitSpeechRecognition" in window);
}

/** Listen once and resolve with the final transcript in `lang` (native script). */
export async function listen(lang: Language, options: ListenOptions = {}): Promise<string> {
  void lang;
  void options;
  throw new SpeechNotImplementedError("listen()");
}

/** Speak `text` in `lang`; resolves when playback ends. */
export async function speak(text: string, lang: Language, options: SpeakOptions = {}): Promise<void> {
  void text;
  void lang;
  void options;
  throw new SpeechNotImplementedError("speak()");
}

/** Stop any current playback or recognition. */
export function stopSpeech(): void {
  // TODO(speech agent)
}

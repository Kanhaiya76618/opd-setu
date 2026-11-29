// Speech I/O for the kiosk and consult screens (docs/ARCHITECTURE.md sections 3 and 4).
//
// STT: if GET /api/status says providers.stt === "sarvam", the answer is recorded with
//      MediaRecorder and POSTed to /api/stt; otherwise the Web Speech API (Chrome) is used with
//      interim results for live captions. In both cases the SAME answer is also recorded with
//      MediaRecorder and returned as `audio`, so the caller can upload it as an evidence clip.
// TTS: POST /api/tts (Sarvam or Piper) and play the WAV; on 503 / error fall back to
//      window.speechSynthesis with the best matching voice.

import { api, ApiError, LANGUAGES, type Language } from "./api";
import { loadStatus } from "./useStatus";

// ---------------------------------------------------------------------------- types

export type ListenErrorCode =
  | "unsupported" // not Chrome / no Web Speech and no server STT
  | "denied" // microphone permission refused
  | "no_mic" // no microphone device
  | "no_speech" // nothing was heard
  | "network" // Web Speech needs internet
  | "failed";

export class ListenError extends Error {
  readonly code: ListenErrorCode;
  constructor(code: ListenErrorCode, message?: string) {
    super(message ?? code);
    this.name = "ListenError";
    this.code = code;
  }
}

export interface ListenResult {
  text: string;
  /** Matches the API's UtteranceSource for real speech. */
  source: "browser_stt" | "server_stt";
  /** The recorded answer (evidence clip). Undefined if recording was not possible. */
  audio?: Blob;
}

export interface ListenOptions {
  /** Stop listening after this much time (ms). Default 20 s. */
  timeoutMs?: number;
  /** Partial results while the patient is still speaking (live captions). */
  onInterim?: (text: string) => void;
  /** Microphone level 0..1 about 20 times a second (level ring animation). */
  onLevel?: (level: number) => void;
  /**
   * Hands-free: stop by itself after the patient finishes speaking (silence detection).
   * Hold-to-talk passes false and calls `stop()` on release.
   */
  autoStop?: boolean;
  signal?: AbortSignal;
}

export interface Listener {
  /** Finish: stop recording and deliver the result. */
  stop: () => void;
  /** Abort without a result (done rejects with code "failed" and message "aborted"). */
  cancel: () => void;
  done: Promise<ListenResult>;
}

export interface SpeakOptions {
  /** 1 = normal; teach-back re-explains slowly with e.g. 0.8. */
  rate?: number;
  signal?: AbortSignal;
}

export type SpeechEngineName = "sarvam" | "piper" | "browser";

// ---------------------------------------------------------------------------- capability

interface RecognitionLike {
  lang: string;
  continuous: boolean;
  interimResults: boolean;
  maxAlternatives: number;
  onresult: ((e: RecognitionEventLike) => void) | null;
  onerror: ((e: { error: string }) => void) | null;
  onend: (() => void) | null;
  start: () => void;
  stop: () => void;
  abort: () => void;
}
interface RecognitionEventLike {
  resultIndex: number;
  results: ArrayLike<ArrayLike<{ transcript: string }> & { isFinal: boolean }>;
}
type RecognitionCtor = new () => RecognitionLike;

function recognitionCtor(): RecognitionCtor | null {
  if (typeof window === "undefined") return null;
  const w = window as unknown as { SpeechRecognition?: RecognitionCtor; webkitSpeechRecognition?: RecognitionCtor };
  return w.SpeechRecognition ?? w.webkitSpeechRecognition ?? null;
}

/** True when this browser can capture a microphone at all (needs localhost or HTTPS). */
export function canRecord(): boolean {
  return (
    typeof navigator !== "undefined" &&
    !!navigator.mediaDevices?.getUserMedia &&
    typeof MediaRecorder !== "undefined"
  );
}

/** True when listening can work here: Web Speech (Chrome) or recording for server STT. */
export function canListen(): boolean {
  return recognitionCtor() !== null || canRecord();
}

/** True when the Web Speech API exists (Chrome). */
export function hasWebSpeech(): boolean {
  return recognitionCtor() !== null;
}

// ---------------------------------------------------------------------------- listening

function pickMime(): string | undefined {
  if (typeof MediaRecorder === "undefined") return undefined;
  for (const mime of ["audio/webm;codecs=opus", "audio/webm", "audio/ogg;codecs=opus", "audio/mp4"]) {
    if (MediaRecorder.isTypeSupported(mime)) return mime;
  }
  return undefined;
}

/**
 * Start listening. Returns immediately with a controller; the mic is open once it returns
 * (or `done` rejects with a ListenError such as "denied").
 */
export function startListening(lang: Language, options: ListenOptions = {}): Listener {
  const { onInterim, onLevel, autoStop = false, timeoutMs = 20_000 } = options;
  let finish: () => void = () => {};
  let abort: () => void = () => {};

  const done = new Promise<ListenResult>((resolve, reject) => {
    let stream: MediaStream | null = null;
    let recorder: MediaRecorder | null = null;
    let recognition: RecognitionLike | null = null;
    let audioCtx: AudioContext | null = null;
    let raf = 0;
    let timer: number | undefined;
    let settled = false;
    let stopRequested = false;
    const chunks: BlobPart[] = [];
    let finalText = "";
    let interimText = "";
    let recognitionDone = false;
    let recorderDone = false;
    let recognitionError: ListenError | null = null;
    let useServer = false;
    let heardVoice = false;
    let silenceSince = 0;

    const cleanup = () => {
      cancelAnimationFrame(raf);
      window.clearTimeout(timer);
      onLevel?.(0);
      stream?.getTracks().forEach((t) => t.stop());
      void audioCtx?.close().catch(() => undefined);
      options.signal?.removeEventListener("abort", onAbort);
    };
    const fail = (err: ListenError) => {
      if (settled) return;
      settled = true;
      cleanup();
      try {
        recognition?.abort();
      } catch {
        /* ignore */
      }
      if (recorder && recorder.state !== "inactive") {
        try {
          recorder.stop();
        } catch {
          /* ignore */
        }
      }
      reject(err);
    };
    const onAbort = () => fail(new ListenError("failed", "aborted"));
    options.signal?.addEventListener("abort", onAbort);

    const request = () => {
      stopRequested = true;
      window.clearTimeout(timer);
      try {
        recognition?.stop();
      } catch {
        /* ignore */
      }
      if (recorder && recorder.state !== "inactive") {
        try {
          recorder.stop();
        } catch {
          recorderDone = true;
        }
      } else {
        recorderDone = true;
      }
      if (!recognition) recognitionDone = true;
      maybeFinish();
    };
    finish = request;
    abort = onAbort;

    const maybeFinish = async () => {
      if (settled || !stopRequested || !recognitionDone || !recorderDone) return;
      settled = true;
      cleanup();
      const audio = chunks.length ? new Blob(chunks, { type: recorder?.mimeType || "audio/webm" }) : undefined;
      try {
        if (useServer) {
          if (!audio || audio.size < 800) throw new ListenError("no_speech");
          const res = await api.stt(audio, lang);
          const text = res.text.trim();
          if (!text) throw new ListenError("no_speech");
          resolve({ text, source: "server_stt", audio });
          return;
        }
        if (recognitionError) throw recognitionError;
        const text = (finalText || interimText).trim();
        if (!text) throw new ListenError("no_speech");
        resolve({ text, source: "browser_stt", audio });
      } catch (err) {
        if (err instanceof ListenError) reject(err);
        else if (err instanceof ApiError && err.status === 503) reject(new ListenError("unsupported", "server STT not available"));
        else reject(new ListenError("failed", err instanceof Error ? err.message : String(err)));
      }
    };

    void (async () => {
      let status;
      try {
        status = await loadStatus();
      } catch {
        status = null;
      }
      useServer = status?.providers.stt === "sarvam";
      const Ctor = recognitionCtor();
      if (!useServer && !Ctor) {
        if (!canRecord()) return fail(new ListenError("unsupported"));
        // No Web Speech (Safari/Firefox) but server STT might still exist later; without it we cannot transcribe.
        return fail(new ListenError("unsupported", "Web Speech not available; use Chrome"));
      }
      if (options.signal?.aborted) return;

      // Microphone (needed for the evidence clip, the level ring, and server STT).
      try {
        if (!navigator.mediaDevices?.getUserMedia) throw new ListenError("unsupported");
        stream = await navigator.mediaDevices.getUserMedia({
          audio: { echoCancellation: true, noiseSuppression: true },
        });
      } catch (err) {
        const name = (err as { name?: string }).name ?? "";
        if (err instanceof ListenError) return fail(err);
        if (name === "NotAllowedError" || name === "SecurityError") return fail(new ListenError("denied"));
        if (name === "NotFoundError" || name === "OverconstrainedError") return fail(new ListenError("no_mic"));
        // Other failure: Web Speech may still work without a recording.
        if (useServer) return fail(new ListenError("failed", String(err)));
      }
      if (settled) {
        stream?.getTracks().forEach((t) => t.stop());
        return;
      }

      if (stream) {
        try {
          const mime = pickMime();
          recorder = new MediaRecorder(stream, mime ? { mimeType: mime } : undefined);
          recorder.ondataavailable = (e) => {
            if (e.data.size > 0) chunks.push(e.data);
          };
          recorder.onstop = () => {
            recorderDone = true;
            void maybeFinish();
          };
          recorder.start(250);
        } catch {
          recorder = null;
          recorderDone = true;
          if (useServer) return fail(new ListenError("failed", "cannot record"));
        }

        // Level meter + silence detection.
        try {
          const AC = window.AudioContext ?? (window as unknown as { webkitAudioContext: typeof AudioContext }).webkitAudioContext;
          audioCtx = new AC();
          const src = audioCtx.createMediaStreamSource(stream);
          const analyser = audioCtx.createAnalyser();
          analyser.fftSize = 512;
          src.connect(analyser); // never connected to destination: no mic-to-speaker echo
          const buf = new Uint8Array(analyser.fftSize);
          const tick = () => {
            analyser.getByteTimeDomainData(buf);
            let sum = 0;
            for (const v of buf) {
              const d = (v - 128) / 128;
              sum += d * d;
            }
            const rms = Math.sqrt(sum / buf.length);
            const level = Math.min(1, rms * 5);
            onLevel?.(level);
            const now = performance.now();
            if (rms > 0.035) {
              heardVoice = true;
              silenceSince = 0;
            } else if (heardVoice && !silenceSince) {
              silenceSince = now;
            }
            // Hands-free + server STT: stop 1.4 s after the patient goes quiet.
            if (autoStop && useServer && heardVoice && silenceSince && now - silenceSince > 1400 && !stopRequested) {
              request();
            }
            raf = requestAnimationFrame(tick);
          };
          raf = requestAnimationFrame(tick);
        } catch {
          /* meter is optional */
        }
      } else {
        recorderDone = true;
      }

      if (!useServer && Ctor) {
        recognition = new Ctor();
        recognition.lang = LANGUAGES[lang].bcp47;
        recognition.continuous = !autoStop;
        recognition.interimResults = true;
        recognition.maxAlternatives = 1;
        recognition.onresult = (e) => {
          let interim = "";
          for (let i = e.resultIndex; i < e.results.length; i++) {
            const r = e.results[i];
            const t = r[0]?.transcript ?? "";
            if (r.isFinal) finalText += (finalText ? " " : "") + t.trim();
            else interim += t;
          }
          interimText = (finalText + " " + interim).trim();
          onInterim?.(interimText);
        };
        recognition.onerror = (e) => {
          switch (e.error) {
            case "not-allowed":
            case "service-not-allowed":
              recognitionError = new ListenError("denied");
              break;
            case "no-speech":
              recognitionError = new ListenError("no_speech");
              break;
            case "audio-capture":
              recognitionError = new ListenError("no_mic");
              break;
            case "network":
              recognitionError = new ListenError("network");
              break;
            case "aborted":
              break;
            default:
              recognitionError = new ListenError("failed", e.error);
          }
        };
        recognition.onend = () => {
          recognitionDone = true;
          // Chrome ends recognition by itself on silence; treat that as the end of the answer.
          if (!stopRequested) request();
          else void maybeFinish();
        };
        try {
          recognition.start();
        } catch (err) {
          return fail(new ListenError("failed", String(err)));
        }
      } else {
        recognitionDone = true;
      }

      timer = window.setTimeout(request, timeoutMs);
    })();
  });

  // Avoid unhandled-rejection noise when a caller cancels and ignores `done`.
  done.catch(() => undefined);

  return { stop: () => finish(), cancel: () => abort(), done };
}

/** Listen once and resolve with the final transcript in `lang` (native script). */
export async function listen(lang: Language, options: ListenOptions = {}): Promise<string> {
  const listener = startListening(lang, { autoStop: true, ...options });
  return (await listener.done).text;
}

// ---------------------------------------------------------------------------- speaking

let currentAudio: HTMLAudioElement | null = null;
let currentUrl: string | null = null;
let cancelCurrent: (() => void) | null = null;

/** Stop any current playback (audio element and speechSynthesis). */
export function stopSpeech(): void {
  cancelCurrent?.();
  cancelCurrent = null;
  if (currentAudio) {
    currentAudio.pause();
    currentAudio.src = "";
    currentAudio = null;
  }
  if (currentUrl) {
    URL.revokeObjectURL(currentUrl);
    currentUrl = null;
  }
  if (typeof speechSynthesis !== "undefined") speechSynthesis.cancel();
}

function loadVoices(): Promise<SpeechSynthesisVoice[]> {
  if (typeof speechSynthesis === "undefined") return Promise.resolve([]);
  const now = speechSynthesis.getVoices();
  if (now.length) return Promise.resolve(now);
  return new Promise((resolve) => {
    const done = () => resolve(speechSynthesis.getVoices());
    speechSynthesis.addEventListener("voiceschanged", done, { once: true });
    window.setTimeout(done, 1200);
  });
}

/** Best installed browser voice for `lang`, or null. */
export async function findBrowserVoice(lang: Language): Promise<SpeechSynthesisVoice | null> {
  const voices = await loadVoices();
  const tag = LANGUAGES[lang].bcp47.toLowerCase();
  const prefix = lang;
  const norm = (v: SpeechSynthesisVoice) => v.lang.toLowerCase().replace("_", "-");
  const candidates = [
    ...voices.filter((v) => norm(v) === tag),
    ...voices.filter((v) => norm(v).startsWith(prefix) && norm(v) !== tag),
  ];
  if (!candidates.length) return null;
  const score = (v: SpeechSynthesisVoice) =>
    (/google|natural|neural|online/i.test(v.name) ? 2 : 0) + (/female|heera|kalpana|valluvar|lekha|veena/i.test(v.name) ? 1 : 0);
  return candidates.sort((a, b) => score(b) - score(a))[0];
}

async function speakWithBrowser(text: string, lang: Language, rate: number, signal?: AbortSignal): Promise<void> {
  if (typeof speechSynthesis === "undefined" || typeof SpeechSynthesisUtterance === "undefined") return;
  const voice = await findBrowserVoice(lang);
  if (signal?.aborted) return;
  await new Promise<void>((resolve) => {
    const u = new SpeechSynthesisUtterance(text);
    u.lang = LANGUAGES[lang].bcp47;
    if (voice) u.voice = voice;
    u.rate = Math.max(0.5, Math.min(1.5, rate * 0.95));
    let finished = false;
    const end = () => {
      if (finished) return;
      finished = true;
      window.clearTimeout(safety);
      cancelCurrent = null;
      resolve();
    };
    // Chrome sometimes never fires onend; never hang the flow.
    const safety = window.setTimeout(end, 4000 + (text.length * 120) / rate);
    u.onend = end;
    u.onerror = end;
    cancelCurrent = () => {
      speechSynthesis.cancel();
      end();
    };
    signal?.addEventListener("abort", () => cancelCurrent?.(), { once: true });
    speechSynthesis.cancel();
    speechSynthesis.speak(u);
  });
}

async function playBlob(blob: Blob, rate: number, signal?: AbortSignal): Promise<void> {
  const url = URL.createObjectURL(blob);
  const audio = new Audio(url);
  audio.playbackRate = rate;
  audio.preservesPitch = true;
  currentAudio = audio;
  currentUrl = url;
  await new Promise<void>((resolve, reject) => {
    let finished = false;
    const end = (err?: unknown) => {
      if (finished) return;
      finished = true;
      cancelCurrent = null;
      if (currentAudio === audio) currentAudio = null;
      if (currentUrl === url) currentUrl = null;
      URL.revokeObjectURL(url);
      if (err) reject(err);
      else resolve();
    };
    audio.onended = () => end();
    audio.onerror = () => end(new Error("audio playback failed"));
    cancelCurrent = () => {
      audio.pause();
      end();
    };
    signal?.addEventListener("abort", () => cancelCurrent?.(), { once: true });
    audio.play().catch((err: unknown) => {
      // Autoplay blocked: do not throw into the flow, the caller shows a "tap to hear" button.
      if ((err as { name?: string }).name === "NotAllowedError") end();
      else end(err);
    });
  });
}

/** Which engine will speak: server (sarvam/piper) or the browser. */
export async function ttsEngine(): Promise<SpeechEngineName> {
  try {
    return (await loadStatus()).providers.tts;
  } catch {
    return "browser";
  }
}

/** Speak `text` in `lang`; resolves when playback ends. Never rejects. */
export async function speak(text: string, lang: Language, options: SpeakOptions = {}): Promise<void> {
  const { rate = 1, signal } = options;
  const clean = text.trim();
  if (!clean || signal?.aborted) return;
  stopSpeech();
  const engine = await ttsEngine();
  if (signal?.aborted) return;
  if (engine !== "browser") {
    try {
      const blob = await api.tts(clean.slice(0, 2400), lang, signal);
      if (signal?.aborted) return;
      await playBlob(blob, rate, signal);
      return;
    } catch (err) {
      if (signal?.aborted) return;
      if (!(err instanceof ApiError) && (err as { name?: string }).name === "AbortError") return;
      // 503 key_not_set (no voice files) or any failure: fall through to the browser voice.
    }
  }
  await speakWithBrowser(clean, lang, rate, signal);
}

// ---------------------------------------------------------------------------- alarm

/** Looping two-tone alarm (emergency screen). Returns a stop function. */
export function startAlarm(): () => void {
  try {
    const AC = window.AudioContext ?? (window as unknown as { webkitAudioContext: typeof AudioContext }).webkitAudioContext;
    const ctx = new AC();
    const gain = ctx.createGain();
    gain.gain.value = 0.18;
    gain.connect(ctx.destination);
    const osc = ctx.createOscillator();
    osc.type = "square";
    osc.connect(gain);
    let high = false;
    const flip = () => {
      osc.frequency.setValueAtTime(high ? 960 : 700, ctx.currentTime);
      high = !high;
    };
    flip();
    osc.start();
    const iv = window.setInterval(flip, 450);
    return () => {
      window.clearInterval(iv);
      try {
        osc.stop();
      } catch {
        /* ignore */
      }
      void ctx.close().catch(() => undefined);
    };
  } catch {
    return () => undefined;
  }
}

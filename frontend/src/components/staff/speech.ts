// Small speech + sound helpers for the staff screens. Prefers lib/speech.ts (kiosk agent)
// and falls back to /api/tts and `speechSynthesis` so the staff screens work either way.
import { api, LANGUAGES, type Language } from "../../lib/api";
import { listen as libListen, speak as libSpeak } from "../../lib/speech";

let current: HTMLAudioElement | null = null;

function playBlob(blob: Blob): Promise<void> {
  return new Promise((resolve, reject) => {
    const url = URL.createObjectURL(blob);
    const audio = new Audio(url);
    current = audio;
    const done = () => {
      URL.revokeObjectURL(url);
      resolve();
    };
    audio.onended = done;
    audio.onerror = () => {
      URL.revokeObjectURL(url);
      reject(new Error("audio playback failed"));
    };
    audio.play().catch(reject);
  });
}

function browserSpeak(text: string, lang: Language): Promise<void> {
  return new Promise((resolve) => {
    if (typeof speechSynthesis === "undefined") return resolve();
    const u = new SpeechSynthesisUtterance(text);
    u.lang = LANGUAGES[lang].bcp47;
    const voice = speechSynthesis.getVoices().find((v) => v.lang.toLowerCase().startsWith(lang));
    if (voice) u.voice = voice;
    const timer = window.setTimeout(resolve, Math.max(4000, text.length * 120));
    u.onend = u.onerror = () => {
      window.clearTimeout(timer);
      resolve();
    };
    speechSynthesis.speak(u);
  });
}

/** Speak `text` in `lang`: lib/speech.ts, else server TTS, else browser voice. Never throws. */
export async function speakText(text: string, lang: Language): Promise<void> {
  if (!text.trim()) return;
  try {
    await libSpeak(text, lang);
    return;
  } catch {
    /* fall through */
  }
  try {
    await playBlob(await api.tts(text, lang));
    return;
  } catch {
    /* fall through */
  }
  await browserSpeak(text, lang);
}

export function stopSpeaking(): void {
  current?.pause();
  if (typeof speechSynthesis !== "undefined") speechSynthesis.cancel();
}

/** Listen once; lib/speech.ts first, then the Web Speech API. Rejects when unsupported. */
export async function listenOnce(lang: Language): Promise<string> {
  try {
    return await libListen(lang);
  } catch {
    /* fall through */
  }
  type Rec = {
    lang: string;
    onresult: ((e: { results: ArrayLike<ArrayLike<{ transcript: string }>> }) => void) | null;
    onerror: ((e: { error: string }) => void) | null;
    onend: (() => void) | null;
    start: () => void;
  };
  const w = window as unknown as { SpeechRecognition?: new () => Rec; webkitSpeechRecognition?: new () => Rec };
  const Ctor = w.SpeechRecognition ?? w.webkitSpeechRecognition;
  if (!Ctor) throw new Error("Speech recognition is not supported in this browser. Type instead.");
  return new Promise<string>((resolve, reject) => {
    const rec = new Ctor();
    rec.lang = LANGUAGES[lang].bcp47;
    let text = "";
    rec.onresult = (e) => {
      text = Array.from(e.results)
        .map((r) => r[0]?.transcript ?? "")
        .join(" ")
        .trim();
    };
    rec.onerror = (e) => reject(new Error(e.error));
    rec.onend = () => resolve(text);
    rec.start();
  });
}

// ------------------------------------------------------------------------ tones (WebAudio)

let ctx: AudioContext | null = null;

export function unlockAudio(): void {
  try {
    ctx ??= new AudioContext();
    void ctx.resume();
  } catch {
    /* no audio */
  }
}

function tone(freq: number, start: number, dur: number, type: OscillatorType, gain = 0.25): void {
  if (!ctx) return;
  const osc = ctx.createOscillator();
  const g = ctx.createGain();
  osc.type = type;
  osc.frequency.value = freq;
  g.gain.setValueAtTime(0.0001, ctx.currentTime + start);
  g.gain.exponentialRampToValueAtTime(gain, ctx.currentTime + start + 0.02);
  g.gain.exponentialRampToValueAtTime(0.0001, ctx.currentTime + start + dur);
  osc.connect(g).connect(ctx.destination);
  osc.start(ctx.currentTime + start);
  osc.stop(ctx.currentTime + start + dur + 0.05);
}

/** Soft three-note chime (waiting-hall board). */
export function playChime(): Promise<void> {
  unlockAudio();
  tone(659, 0, 0.5, "sine");
  tone(880, 0.25, 0.5, "sine");
  tone(1175, 0.5, 0.9, "sine");
  return new Promise((r) => window.setTimeout(r, 1500));
}

/** Urgent alternating alarm (desk red-flag alerts). */
export function playAlarm(): void {
  unlockAudio();
  for (let i = 0; i < 6; i++) tone(i % 2 ? 660 : 990, i * 0.28, 0.26, "square", 0.18);
}

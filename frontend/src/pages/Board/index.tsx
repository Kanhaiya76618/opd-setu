import { useCallback, useEffect, useRef, useState } from "react";
import { Link } from "react-router-dom";
import TokenCard from "../../components/TokenCard";
import { BellIcon, DEPT_ICONS, VolumeIcon } from "../../components/staff/icons";
import { playChime, speakText, unlockAudio } from "../../components/staff/speech";
import { api, DEPARTMENTS, type DepartmentId, type Language, type QueueItem } from "../../lib/api";
import { useHospitalSocket } from "../../lib/ws";

const DEPT_IDS = Object.keys(DEPARTMENTS) as DepartmentId[];

/** Spoken digits ("DN-012" -> "D N 0 1 2") so TTS reads the token clearly. */
const spell = (token: string) => token.replace(/-/g, " ").replace(/([A-Z])/g, "$1 ").replace(/(\d)/g, "$1 ").trim();
const roomNo = (room: string) => room.replace(/\D+/g, "") || room;

type Texts = Record<Language, string>;

/** Announcement texts from the event payload when the server provides them, else a local template. */
function announcementsFor(item: QueueItem): Texts {
  const raw = (item as unknown as { announcements?: Partial<Texts>; announcement?: Partial<Texts> });
  const given = raw.announcements ?? raw.announcement ?? {};
  const t = spell(item.token);
  const r = roomNo(item.room);
  return {
    ta: given.ta ?? `டோக்கன் ${t}. அறை எண் ${r} க்கு வாருங்கள்.`,
    hi: given.hi ?? `टोकन ${t}. कृपया कमरा नंबर ${r} में आइए।`,
    en: given.en ?? `Token ${t}. Please go to room ${r}.`,
  };
}

export default function Board() {
  const [items, setItems] = useState<QueueItem[]>([]);
  const [enabled, setEnabled] = useState(false);
  const [flash, setFlash] = useState<string | null>(null);
  const [saying, setSaying] = useState<Language | null>(null);
  const chain = useRef<Promise<void>>(Promise.resolve());
  const enabledRef = useRef(false);

  const reload = useCallback(() => {
    api.getQueue().then(setItems, () => undefined);
  }, []);

  useEffect(() => {
    reload();
    const t = window.setInterval(reload, 10000);
    return () => window.clearInterval(t);
  }, [reload]);

  const announce = useCallback((item: QueueItem) => {
    chain.current = chain.current.then(async () => {
      setFlash(item.token);
      if (enabledRef.current) {
        await playChime();
        const texts = announcementsFor(item);
        for (const lang of ["ta", "hi", "en"] as const) {
          setSaying(lang);
          await speakText(texts[lang], lang);
        }
        setSaying(null);
      }
      window.setTimeout(() => setFlash((f) => (f === item.token ? null : f)), 4000);
    });
  }, []);

  const { connected } = useHospitalSocket((ev) => {
    if (ev.type === "token.called") {
      setItems((p) => [ev.data, ...p.filter((i) => i.token !== ev.data.token)]);
      announce(ev.data);
    } else if (ev.type === "queue.updated") {
      reload();
    }
  });

  const enable = () => {
    unlockAudio();
    enabledRef.current = true;
    setEnabled(true);
    void speakText("", "en");
    void playChime();
  };

  const called = items.filter((i) => i.status === "called");
  const waiting = items
    .filter((i) => i.status === "waiting")
    .sort((a, b) => a.created_at.localeCompare(b.created_at));
  const byRoom = DEPT_IDS.map((id) => ({
    id,
    now: called.filter((i) => i.department === id).sort((a, b) => b.created_at.localeCompare(a.created_at))[0],
    next: waiting.filter((i) => i.department === id).slice(0, 1)[0],
  }));

  return (
    <div className="flex min-h-dvh flex-col bg-slate-900 text-white">
      {!enabled && (
        <div className="fixed inset-0 z-50 flex flex-col items-center justify-center gap-6 bg-slate-900/95 p-8 text-center">
          <BellIcon className="size-24 text-amber-400" />
          <h1 className="text-5xl font-extrabold">Waiting-hall board</h1>
          <p className="max-w-xl text-2xl text-slate-300">Browsers block sound until you click once.</p>
          <button type="button" onClick={enable} className="inline-flex items-center gap-3 rounded-2xl bg-amber-400 px-10 py-5 text-3xl font-extrabold text-slate-900 hover:bg-amber-300">
            <VolumeIcon className="size-9" /> Click to enable sound
          </button>
          <button type="button" onClick={() => setEnabled(true)} className="text-lg text-slate-400 underline">Continue without sound</button>
        </div>
      )}

      <header className="flex items-center gap-6 px-10 py-5">
        <Link to="/" className="flex items-center gap-3 text-3xl font-extrabold text-white no-underline">
          <img src="/favicon.svg" alt="" className="size-10" /> OPD Setu
        </Link>
        <p className="flex-1 text-2xl text-slate-300">
          Now calling <span lang="ta">· இப்போது அழைக்கிறோம்</span> <span lang="hi">· अभी बुला रहे हैं</span>
        </p>
        <span className="flex items-center gap-2 text-lg text-slate-300">
          <span className={`size-3 rounded-full ${connected ? "bg-emerald-400" : "bg-red-500"}`} />
          {saying ? { ta: "தமிழ்", hi: "हिन्दी", en: "English" }[saying] : connected ? "Live" : "Reconnecting…"}
        </span>
      </header>

      <main className="grid flex-1 grid-cols-1 gap-8 px-10 pb-8 xl:grid-cols-[minmax(0,2fr)_minmax(0,1fr)]">
        <section aria-label="Now calling">
          <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
            {byRoom.map(({ id, now }) => {
              const Icon = DEPT_ICONS[id];
              return (
                <div
                  key={id}
                  className={`flex items-center gap-5 rounded-3xl border-4 p-6 transition ${
                    now && flash === now.token
                      ? "animate-pulse border-amber-400 bg-amber-400/20"
                      : now
                        ? "border-emerald-500 bg-emerald-500/10"
                        : "border-slate-700 bg-slate-800"
                  }`}
                >
                  <Icon className={`size-14 shrink-0 ${now ? "text-emerald-300" : "text-slate-500"}`} />
                  <div className="min-w-0 flex-1">
                    <p className="truncate text-2xl text-slate-300">
                      {DEPARTMENTS[id].room} · {DEPARTMENTS[id].name.replace(/ \(.*\)/, "")}
                    </p>
                    <p className={`font-mono text-7xl font-extrabold leading-tight ${now ? "text-white" : "text-slate-600"}`}>
                      {now ? now.token : "—"}
                    </p>
                  </div>
                </div>
              );
            })}
          </div>
        </section>

        <aside aria-label="Next up" className="rounded-3xl bg-slate-800 p-6">
          <h2 className="mb-4 text-3xl font-bold text-amber-300">Next up <span lang="hi" className="text-xl font-normal text-slate-300">· अगला</span></h2>
          {waiting.length === 0 ? (
            <p className="text-2xl text-slate-400">No one waiting.</p>
          ) : (
            <ul className="space-y-3 text-ink">
              {waiting.slice(0, 7).map((w) => (
                <li key={w.token}>
                  <TokenCard token={w.token} department={w.department} room={w.room} />
                </li>
              ))}
            </ul>
          )}
          {waiting.length > 7 && <p className="mt-3 text-xl text-slate-400">+ {waiting.length - 7} more</p>}
        </aside>
      </main>
      <footer className="px-10 pb-4 text-lg text-slate-400">
        Emergency? Go to Counter 1 now. <span lang="ta">அவசரம் என்றால் கவுண்டர் 1.</span> <span lang="hi">आपातकाल: काउंटर 1।</span>
      </footer>
    </div>
  );
}
